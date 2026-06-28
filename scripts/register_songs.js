const hre = require("hardhat");

const SONGS = [
  { title: "Neon Dreams", artist: "DJ Merkle", genre: 0, duration: 240 },
  { title: "Cosmic Rain", artist: "Satoshi Beats", genre: 1, duration: 195 },
  { title: "Digital Sunset", artist: "Vitalik Keys", genre: 2, duration: 210 },
  { title: "Quantum Beat", artist: "Gavin Strings", genre: 3, duration: 180 },
  { title: "Echo Chamber", artist: "Hal Horns", genre: 4, duration: 265 },
  { title: "Neural Path", artist: "Nick Drums", genre: 5, duration: 220 },
  { title: "Binary Stars", artist: "Andre Bass", genre: 6, duration: 198 },
  { title: "Waveform", artist: "Charles Synth", genre: 7, duration: 245 },
  { title: "Crypto Pulse", artist: "DJ Merkle", genre: 0, duration: 200 },
  { title: "Blockchain Blues", artist: "Satoshi Beats", genre: 1, duration: 230 },
];

async function main() {
  const registryAddress = process.env.REGISTRY_ADDRESS;
  if (!registryAddress) {
    console.error("Set REGISTRY_ADDRESS env var");
    process.exit(1);
  }

  const Registry = await hre.ethers.getContractFactory("SongMetadataRegistry");
  const registry = Registry.attach(registryAddress);

  for (let i = 0; i < SONGS.length; i++) {
    const s = SONGS[i];
    const tx = await registry.registerSong(i, s.title, s.artist, s.genre, s.duration);
    await tx.wait();
    console.log(`Registered song ${i}: ${s.title} by ${s.artist}`);
  }
  console.log(`\nRegistered ${SONGS.length} songs`);
}

main().catch(console.error);
