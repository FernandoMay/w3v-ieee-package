const { expect } = require("chai");
const { ethers } = require("hardhat");

describe("W3VVoting", function () {
  let token, registry, voting, owner, voter1;

  beforeEach(async function () {
    [owner, voter1] = await ethers.getSigners();

    const W3VToken = await ethers.getContractFactory("W3VToken");
    token = await W3VToken.deploy();
    await token.waitForDeployment();

    const Registry = await ethers.getContractFactory("SongMetadataRegistry");
    registry = await Registry.deploy();
    await registry.waitForDeployment();

    const W3VVoting = await ethers.getContractFactory("W3VVoting");
    voting = await W3VVoting.deploy(
      await token.getAddress(),
      await registry.getAddress(),
      3 // W3VFull
    );
    await voting.waitForDeployment();

    // Transfer tokens to voter1
    await token.transfer(voter1.address, ethers.parseEther("1000"));

    // Register songs
    await registry.registerSong(0, "Test Song", "Test Artist", 0, 200);
    await registry.registerSong(1, "Song Two", "Artist Two", 1, 180);
  });

  it("should register a voter", async function () {
    await token.connect(voter1).approve(await voting.getAddress(), ethers.parseEther("100"));
    await voting.connect(voter1).registerVoter();
    const v = await voting.voters(voter1.address);
    expect(v.registered).to.be.true;
  });

  it("should cast a vote in W3VFull mode", async function () {
    await token.connect(voter1).approve(await voting.getAddress(), ethers.parseEther("100"));
    await voting.connect(voter1).registerVoter();

    await voting.connect(voter1).castVote(0, 75);
    await voting.connect(voter1).castVote(1, 60);

    const score0 = await voting.getSongScore(0, 0);
    expect(score0).to.be.gt(0);
  });

  it("should finalize a round", async function () {
    await token.connect(voter1).approve(await voting.getAddress(), ethers.parseEther("100"));
    await voting.connect(voter1).registerVoter();
    await voting.connect(voter1).castVote(0, 80);

    await voting.finalizeRound();
    expect(await voting.getRoundCount()).to.equal(1);
  });

  it("should reject unregistered voters", async function () {
    await expect(
      voting.connect(voter1).castVote(0, 50)
    ).to.be.revertedWith("Not registered");
  });
});
