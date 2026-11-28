// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

/// @title DocumentRegistry (v2)
/// @notice Anchors Merkle roots of batched salted document commitments, keccak256(sha256(file) ‖ salt),
/// so anyone can later check that a file is unchanged. No PHI, no identities, no consent logic
/// (AGENTS.md §3.5). v2 is a new deployment whose functions are a superset of v1's.
contract DocumentRegistry {
    struct Entry {
        address registrar;
        uint64 timestamp;
    }

    address public immutable owner; // a cold key: only sets registrars
    mapping(address => bool) public registrars; // the API's relayer, later labs that sign their own reports
    mapping(bytes32 => Entry) public entries; // commitment => who registered it, and when
    mapping(bytes32 => uint64) public roots; // batch Merkle root => first (and only) anchor time

    event RegistrarSet(address indexed registrar, bool allowed);
    event Registered(bytes32 indexed commitment, address indexed registrar, uint64 timestamp);
    event RootAnchored(bytes32 indexed root, address indexed registrar, uint64 timestamp);

    error NotOwner();
    error NotRegistrar();
    error ZeroCommitment();
    error AlreadyRegistered();
    error ZeroRoot();
    error AlreadyAnchored();

    constructor() {
        owner = msg.sender;
    }

    modifier onlyOwner() {
        if (msg.sender != owner) revert NotOwner();
        _;
    }

    modifier onlyRegistrar() {
        if (!registrars[msg.sender]) revert NotRegistrar();
        _;
    }

    /// @notice Removing a registrar is also the emergency stop.
    function setRegistrar(address registrar, bool allowed) external onlyOwner {
        registrars[registrar] = allowed;
        emit RegistrarSet(registrar, allowed);
    }

    function register(bytes32 commitment) external onlyRegistrar {
        if (commitment == bytes32(0)) revert ZeroCommitment();
        if (entries[commitment].timestamp != 0) revert AlreadyRegistered();
        entries[commitment] = Entry(msg.sender, uint64(block.timestamp));
        emit Registered(commitment, msg.sender, uint64(block.timestamp));
    }

    function anchorRoot(bytes32 root) external onlyRegistrar {
        if (root == bytes32(0)) revert ZeroRoot();
        if (roots[root] != 0) revert AlreadyAnchored();
        roots[root] = uint64(block.timestamp);
        emit RootAnchored(root, msg.sender, uint64(block.timestamp));
    }

    function verify(bytes32 commitment) external view returns (bool registered, address registrar, uint64 timestamp) {
        Entry memory e = entries[commitment];
        return (e.timestamp != 0, e.registrar, e.timestamp);
    }

    /// @notice The reference Merkle check (Plan 06 §5.1). It does not say whether `root` is anchored:
    /// read `roots(root)` too. Compute `leaf` yourself as keccak256(0x00 ‖ kind ‖ payload); a leaf
    /// hash taken on trust could be an inner node.
    function verifyInclusion(bytes32 leaf, bytes32[] calldata proof, bytes32 root) external pure returns (bool) {
        for (uint256 i = 0; i < proof.length; i++) {
            (bytes32 a, bytes32 b) = leaf < proof[i] ? (leaf, proof[i]) : (proof[i], leaf);
            leaf = keccak256(abi.encodePacked(bytes1(0x01), a, b));
        }
        return leaf == root;
    }
}
