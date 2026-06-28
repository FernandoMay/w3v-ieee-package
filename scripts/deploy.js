const hre = require("hardhat");

async function main() {
  const [deployer] = await hre.ethers.getSigners();
  console.log("Deploying with account:", deployer.address);
  console.log("Balance:", (await deployer.provider.getBalance(deployer.address)).toString());

  // Deploy W3VToken
  const W3VToken = await hre.ethers.getContractFactory("W3VToken");
  const token = await W3VToken.deploy();
  await token.waitForDeployment();
  console.log("W3VToken deployed to:", await token.getAddress());

  // Deploy SongMetadataRegistry
  const Registry = await hre.ethers.getContractFactory("SongMetadataRegistry");
  const registry = await Registry.deploy();
  await registry.waitForDeployment();
  console.log("SongMetadataRegistry deployed to:", await registry.getAddress());

  // Deploy W3VVoting in W3VFull mode
  const W3VVoting = await hre.ethers.getContractFactory("W3VVoting");
  const voting = await W3VVoting.deploy(
    await token.getAddress(),
    await registry.getAddress(),
    3 // W3VFull mode
  );
  await voting.waitForDeployment();
  console.log("W3VVoting deployed to:", await voting.getAddress());

  // Transfer ownership and tokens to voting contract
  await token.transfer(await voting.getAddress(), hre.ethers.parseEther("500000"));
  console.log("Transferred 500,000 W3V to voting contract");

  console.log("\nDeployment complete!");
  console.log("====================");
  console.log("W3VToken:", await token.getAddress());
  console.log("Registry:", await registry.getAddress());
  console.log("W3VVoting:", await voting.getAddress());
}

main().catch((error) => {
  console.error(error);
  process.exitCode = 1;
});
