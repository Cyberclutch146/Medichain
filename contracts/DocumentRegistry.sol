// SPDX-License-Identifier: MIT
pragma solidity ^0.8.24;

/// @title DocumentRegistry
/// @notice Records salted document commitments, keccak256(sha256(file) ‖ salt), so anyone can
/// later check that a file is unchanged. No PHI, no identities, no consent logic (AGENTS.md §3.5).
contract DocumentRegistry {
    struct Entry {
        address registrar;
        uint64 timestamp;
    }

    address public immutable owner;
    mapping(address => bool) public registrars; // the API's relayer, later labs that sign their own reports
    mapping(bytes32 => Entry) public entries; // commitment => who registered it, and when
    mapping(bytes32 => uint64) public roots; // audit-log Merkle root => anchor time

    event RegistrarSet(address indexed registrar, bool allowed);
    event Registered(bytes32 indexed commitment, address indexed registrar, uint64 timestamp);
    event RootAnchored(bytes32 indexed root, uint64 timestamp);

    error NotOwner();
    error NotRegistrar();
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

    function register(bytes32 commitment) external {
        if (!registrars[msg.sender]) revert NotRegistrar();
        if (commitment == bytes32(0)) revert ZeroCommitment();
        if (entries[commitment].timestamp != 0) revert AlreadyRegistered();
        entries[commitment] = Entry(msg.sender, uint64(block.timestamp));
        emit Registered(commitment, msg.sender, uint64(block.timestamp));
    }

    function anchorRoot(bytes32 root) external onlyOwner {
        roots[root] = uint64(block.timestamp);
        emit RootAnchored(root, uint64(block.timestamp));
    }

    function verify(bytes32 commitment) external view returns (bool registered, address registrar, uint64 timestamp) {
        Entry memory e = entries[commitment];
        return (e.timestamp != 0, e.registrar, e.timestamp);
    }
}
