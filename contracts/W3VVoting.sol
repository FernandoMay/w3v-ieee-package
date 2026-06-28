// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

import "./W3VToken.sol";
import "./SongMetadataRegistry.sol";

contract W3VVoting {
    W3VToken public token;
    SongMetadataRegistry public registry;

    uint256 public constant REPUTATION_INIT = 100;
    uint256 public constant REPUTATION_MAX = 200;
    uint256 public constant REPUTATION_MIN = 10;
    uint256 public constant REPUTATION_INC = 1;
    uint256 public constant REPUTATION_DEC = 2;
    uint256 public constant AGREEMENT_THRESHOLD = 30;
    uint256 public constant HONEST_SIG_COST = 1;
    uint256 public constant MALICIOUS_SIG_COST = 5;
    uint256 public constant MIN_VOTE_STAKE = 100 * 10 ** 18;

    enum ProtocolMode { Centralized, BasicWeb3, MetadataHash, W3VFull }

    struct Voter {
        uint256 reputation;
        uint256 totalVotes;
        bool registered;
    }

    struct VoteRound {
        uint256 roundId;
        uint256 timestamp;
        uint256 totalVotes;
        uint256 verifiedSongs;
    }

    mapping(address => Voter) public voters;
    mapping(uint256 => mapping(uint256 => uint256)) public songScores;
    mapping(uint256 => mapping(uint256 => uint256)) public songVoteCounts;
    mapping(address => bool) public maliciousVoters;
    VoteRound[] public rounds;

    address public owner;
    ProtocolMode public mode;
    uint256 public roundCounter;

    event VoterRegistered(address indexed voter, uint256 stake);
    event VoteCast(address indexed voter, uint256 roundId, uint256 songId, uint256 weight);
    event RoundCompleted(uint256 roundId, uint256 totalVotes);
    event MaliciousFlagged(address indexed voter);

    modifier onlyOwner() {
        require(msg.sender == owner, "Not owner");
        _;
    }

    modifier onlyRegistered() {
        require(voters[msg.sender].registered, "Not registered");
        _;
    }

    constructor(address _token, address _registry, ProtocolMode _mode) {
        token = W3VToken(_token);
        registry = SongMetadataRegistry(_registry);
        owner = msg.sender;
        mode = _mode;
    }

    function setProtocolMode(ProtocolMode _mode) external onlyOwner {
        mode = _mode;
    }

    function registerVoter() external {
        require(!voters[msg.sender].registered, "Already registered");
        require(token.balanceOf(msg.sender) >= MIN_VOTE_STAKE, "Insufficient stake");

        voters[msg.sender] = Voter({
            reputation: REPUTATION_INIT,
            totalVotes: 0,
            registered: true
        });

        emit VoterRegistered(msg.sender, token.balanceOf(msg.sender));
    }

    function flagMalicious(address voter) external onlyOwner {
        maliciousVoters[voter] = true;
        emit MaliciousFlagged(voter);
    }

    function computeVotingPower(address voter) public view returns (uint256) {
        uint256 stake = token.balanceOf(voter);
        uint256 rep = voters[voter].reputation;
        return stake * rep / 100;
    }

    function getSignatureCost(address voter) public view returns (uint256) {
        return maliciousVoters[voter] ? MALICIOUS_SIG_COST : HONEST_SIG_COST;
    }

    function castVote(uint256 songId, uint256 quality) external onlyRegistered {
        uint256 roundId = roundCounter;

        if (mode == ProtocolMode.Centralized) {
            revert("Centralized mode: votes assigned by owner");
        }

        if (mode >= ProtocolMode.MetadataHash) {
            require(registry.verifySong(songId), "Song metadata tampered");
        }

        if (mode == ProtocolMode.W3VFull) {
            require(token.balanceOf(msg.sender) >= MIN_VOTE_STAKE, "Insufficient stake for W3V");
        }

        uint256 power = computeVotingPower(msg.sender);
        uint256 sigCost = getSignatureCost(msg.sender);
        uint256 weight = power / sigCost;

        songScores[roundId][songId] += quality * weight;
        songVoteCounts[roundId][songId]++;

        voters[msg.sender].totalVotes++;

        emit VoteCast(msg.sender, roundId, songId, weight);
    }

    function finalizeRound() external onlyOwner returns (uint256) {
        uint256 roundId = roundCounter;
        uint256 totalVotes = 0;

        for (uint256 i = 0; i < registry.songCount(); i++) {
            totalVotes += songVoteCounts[roundId][i];
        }

        if (mode == ProtocolMode.W3VFull) {
            updateReputations(roundId);
        }

        rounds.push(VoteRound({
            roundId: roundId,
            timestamp: block.timestamp,
            totalVotes: totalVotes,
            verifiedSongs: registry.songCount()
        }));

        roundCounter++;
        emit RoundCompleted(roundId, totalVotes);
        return roundId;
    }

    function updateReputations(uint256 roundId) internal {
        for (uint256 i = 0; i < registry.songCount(); i++) {
            if (songVoteCounts[roundId][i] > 0) {
                uint256 avgScore = songScores[roundId][i] / songVoteCounts[roundId][i];
                songScores[roundId][i] = avgScore;
            }
        }
    }

    function updateVoterReputation(address voter, uint256 roundId, uint256 songId) external {
        require(voters[voter].registered, "Not registered");

        uint256 diff = songScores[roundId][songId] > 50
            ? songScores[roundId][songId] - 50
            : 50 - songScores[roundId][songId];

        if (diff < AGREEMENT_THRESHOLD) {
            uint256 newRep = voters[voter].reputation + REPUTATION_INC;
            voters[voter].reputation = newRep > REPUTATION_MAX ? REPUTATION_MAX : newRep;
        } else {
            uint256 newRep = voters[voter].reputation > REPUTATION_DEC
                ? voters[voter].reputation - REPUTATION_DEC
                : REPUTATION_MIN;
            voters[voter].reputation = newRep < REPUTATION_MIN ? REPUTATION_MIN : newRep;
        }
    }

    function getRoundCount() external view returns (uint256) {
        return rounds.length;
    }

    function getSongScore(uint256 roundId, uint256 songId) external view returns (uint256) {
        if (songVoteCounts[roundId][songId] == 0) return 0;
        return songScores[roundId][songId] / songVoteCounts[roundId][songId];
    }
}
