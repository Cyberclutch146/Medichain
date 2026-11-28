// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

/// @title DocumentRegistry
/// @notice Records salted document commitments, keccak256(sha256(file) ‖ salt), and EIP-712
/// lab-signed issuances so anyone can verify integrity and origin. No PHI or identities on chain.
contract DocumentRegistry {
    struct Entry {
        address registrar;
        uint64 timestamp;
    }

    bytes32 private constant DOMAIN_TYPEHASH =
        keccak256("EIP712Domain(string name,string version,uint256 chainId,address verifyingContract)");
    bytes32 private constant NAME_HASH = keccak256("MediChain DocumentRegistry");
    bytes32 private constant VERSION_HASH = keccak256("1");
    bytes32 private constant SIGNED_TYPEHASH =
        keccak256("SignedRegistration(bytes32 commitment,uint64 issuedAt)");
    uint256 private constant SECP256K1N_HALF =
        0x7FFFFFFFFFFFFFFFFFFFFFFFFFFFFFFF5D576E7357A4501DDFE92F46681B20A0;

    address public immutable owner;
    mapping(address => bool) public registrars; // API relayer & allowed registrars
    mapping(address => bool) public issuers; // allowlisted lab signing addresses
    mapping(bytes32 => Entry) public entries; // commitment => who registered it, and when
    mapping(bytes32 => uint64) public issuedAts; // commitment => lab-attested issuance time
    mapping(bytes32 => uint64) public roots; // audit-log Merkle root => anchor time

    event RegistrarSet(address indexed registrar, bool allowed);
    event IssuerSet(address indexed issuer, bool allowed);
    event Registered(bytes32 indexed commitment, address indexed registrar, uint64 timestamp);
    event SignedRegistered(bytes32 indexed commitment, address indexed issuer, uint64 issuedAt);
    event RootAnchored(bytes32 indexed root, uint64 timestamp);

    error NotOwner();
    error NotRegistrar();
    error NotIssuer();
    error InvalidSignature();
    error ZeroCommitment();
    error AlreadyRegistered();

    constructor() {
        owner = msg.sender;
    }

    modifier onlyOwner() {
        if (msg.sender != owner) revert NotOwner();
        _;
    }

    function setRegistrar(address registrar, bool allowed) external onlyOwner {
        registrars[registrar] = allowed;
        emit RegistrarSet(registrar, allowed);
    }

    function setIssuer(address issuer, bool allowed) external onlyOwner {
        issuers[issuer] = allowed;
        emit IssuerSet(issuer, allowed);
    }

    function domainSeparator() public view returns (bytes32) {
        return keccak256(abi.encode(DOMAIN_TYPEHASH, NAME_HASH, VERSION_HASH, block.chainid, address(this)));
    }

    function register(bytes32 commitment) external {
        if (!registrars[msg.sender]) revert NotRegistrar();
        if (commitment == bytes32(0)) revert ZeroCommitment();
        if (entries[commitment].timestamp != 0) revert AlreadyRegistered();
        entries[commitment] = Entry(msg.sender, uint64(block.timestamp));
        emit Registered(commitment, msg.sender, uint64(block.timestamp));
    }

    function registerSigned(bytes32 commitment, uint64 issuedAt, bytes calldata sig) external {
        if (commitment == bytes32(0)) revert ZeroCommitment();
        if (entries[commitment].timestamp != 0) revert AlreadyRegistered();
        address signer = _recoverSigned(commitment, issuedAt, sig);
        if (!issuers[signer] && !registrars[signer]) revert NotIssuer();
        entries[commitment] = Entry(signer, uint64(block.timestamp));
        issuedAts[commitment] = issuedAt;
        emit Registered(commitment, signer, uint64(block.timestamp));
        emit SignedRegistered(commitment, signer, issuedAt);
    }

    function _recoverSigned(bytes32 commitment, uint64 issuedAt, bytes calldata sig) private view returns (address) {
        if (sig.length != 65) revert InvalidSignature();
        bytes32 r;
        bytes32 s;
        uint8 v;
        assembly {
            r := calldataload(sig.offset)
            s := calldataload(add(sig.offset, 32))
            v := byte(0, calldataload(add(sig.offset, 64)))
        }
        if (v < 27) v += 27;
        if (v != 27 && v != 28) revert InvalidSignature();
        if (uint256(s) > SECP256K1N_HALF) revert InvalidSignature();
        bytes32 structHash = keccak256(abi.encode(SIGNED_TYPEHASH, commitment, issuedAt));
        bytes32 digest = keccak256(abi.encodePacked("\x19\x01", domainSeparator(), structHash));
        address signer = ecrecover(digest, v, r, s);
        if (signer == address(0)) revert InvalidSignature();
        return signer;
    }

    function anchorRoot(bytes32 root) external onlyOwner {
        roots[root] = uint64(block.timestamp);
        emit RootAnchored(root, uint64(block.timestamp));
    }

    function verify(bytes32 commitment) external view returns (bool registered, address registrar, uint64 timestamp) {
        Entry memory e = entries[commitment];
        return (e.timestamp != 0, e.registrar, e.timestamp);
    }

    function issuerOf(bytes32 commitment) external view returns (address issuer, uint64 issuedAt) {
        Entry memory e = entries[commitment];
        uint64 issued = issuedAts[commitment];
        return (issued != 0 ? e.registrar : address(0), issued);
    }
}
