const hre = require("hardhat");

async function main() {
  const votingAddress = process.env.VOTING_ADDRESS;
  const tokenAddress = process.env.TOKEN_ADDRESS;
  if (!votingAddress || !tokenAddress) {
    console.error("Set VOTING_ADDRESS and TOKEN_ADDRESS env vars");
    process.exit(1);
  }

  const [signer] = await hre.ethers.getSigners();

  // Get token and approve
  const W3VToken = await hre.ethers.getContractFactory("W3VToken");
  const token = W3VToken.attach(tokenAddress);

  // Register voter
  const W3VVoting = await hre.ethers.getContractFactory("W3VVoting");
  const voting = W3VVoting.attach(votingAddress);

  const tx1 = await voting.registerVoter();
  await tx1.wait();
  console.log("Registered as voter");

  // Cast votes for songs 0-4
  for (let songId = 0; songId < 5; songId++) {
    const quality = 50 + Math.floor(Math.random() * 50);
    const tx2 = await voting.castVote(songId, quality);
    await tx2.wait();
    console.log(`Voted for song ${songId} with quality ${quality}`);
  }

  // Finalize round
  const tx3 = await voting.finalizeRound();
  await tx3.wait();
  console.log("Round finalized");
}

main().catch(console.error);
