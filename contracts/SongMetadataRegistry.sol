// SPDX-License-Identifier: MIT
pragma solidity ^0.8.20;

contract SongMetadataRegistry {
    struct SongMetadata {
        uint256 songId;
        string title;
        string artist;
        uint8 genre;
        uint256 duration;
        uint256 timestamp;
        bytes32 hash;
        bytes32 previousHash;
        bool exists;
    }

    SongMetadata[] public songs;
    mapping(uint256 => uint256) private songIdToIndex;
    uint256 public songCount;

    event SongRegistered(uint256 indexed songId, string title, string artist, bytes32 hash);
    event MetadataTampered(uint256 indexed songId, address detector);

    modifier songExists(uint256 songId) {
        require(songIdToIndex[songId] > 0 || songs[0].songId == songId, "Song not found");
        _;
    }

    function registerSong(
        uint256 songId,
        string calldata title,
        string calldata artist,
        uint8 genre,
        uint256 duration
    ) external {
        require(songIdToIndex[songId] == 0, "Song already registered");

        bytes32 prevHash = songs.length == 0 ? bytes32(0) : songs[songs.length - 1].hash;
        bytes32 hash = computeHash(songId, title, artist, genre, duration, block.timestamp, prevHash);

        SongMetadata memory meta = SongMetadata({
            songId: songId,
            title: title,
            artist: artist,
            genre: genre,
            duration: duration,
            timestamp: block.timestamp,
            hash: hash,
            previousHash: prevHash,
            exists: true
        });

        songs.push(meta);
        songIdToIndex[songId] = songs.length;
        songCount++;

        emit SongRegistered(songId, title, artist, hash);
    }

    function verifySong(uint256 songId) external view returns (bool) {
        uint256 idx = songIdToIndex[songId] - 1;
        SongMetadata storage meta = songs[idx];
        bytes32 expected = computeHash(
            meta.songId, meta.title, meta.artist,
            meta.genre, meta.duration, meta.timestamp, meta.previousHash
        );
        return expected == meta.hash;
    }

    function getSong(uint256 songId) external view returns (SongMetadata memory) {
        uint256 idx = songIdToIndex[songId] - 1;
        return songs[idx];
    }

    function computeHash(
        uint256 songId,
        string memory title,
        string memory artist,
        uint8 genre,
        uint256 duration,
        uint256 timestamp,
        bytes32 previousHash
    ) public pure returns (bytes32) {
        return keccak256(abi.encodePacked(songId, title, artist, genre, duration, timestamp, previousHash));
    }
}
