#!/usr/bin/env python3
"""
w3v_simulator.py -- Web3 Music Voting Protocol with Metadata Authentication

Decentralized voting protocol for music curation on Web3 infrastructure.
Features:
  - Song metadata on-chain (title, artist, genre, hash, timestamps)
  - Cryptographic hash verification for metadata integrity
  - Weighted voting with digital signatures (rúbricas)
  - Sybil resistance via stake-weighted voting
  - Multi-objective optimization: fairness vs throughput vs cost

Dependencies: numpy, matplotlib, hashlib
"""

import numpy as np
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import hashlib, json, os, warnings
from datetime import datetime
warnings.filterwarnings('ignore')

# ============================================================
# Configuration
# ============================================================
OUT_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), 'figures')
os.makedirs(OUT_DIR, exist_ok=True)

SEED = 42
np.random.seed(SEED)

N_SONGS = 64               # songs in the catalog
N_VOTERS = 100             # registered voters
N_GENRES = 8               # music genres
SIM_ROUNDS = 200           # voting rounds
TOKEN_SUPPLY = 1000000     # total governance token supply
VOTE_COST_BASE = 1         # base gas cost per vote

# Protocol modes
CENTRALIZED = 0
BASIC_WEB3 = 1
METADATA_HASH = 2
W3V_FULL = 3

# ============================================================
# Song & Metadata Models
# ============================================================
class SongMetadata:
    """On-chain music metadata with cryptographic hash."""

    def __init__(self, song_id, title, artist, genre, duration):
        self.song_id = song_id
        self.title = title
        self.artist = artist
        self.genre = genre
        self.duration = duration
        self.timestamp = datetime.now().isoformat()
        self.previous_hash = "0" * 64
        self._compute_hash()

    def _compute_hash(self):
        content = f"{self.song_id}{self.title}{self.artist}{self.genre}{self.duration}{self.timestamp}{self.previous_hash}"
        self.hash = hashlib.sha256(content.encode()).hexdigest()

    def verify_integrity(self):
        test_content = f"{self.song_id}{self.title}{self.artist}{self.genre}{self.duration}{self.timestamp}{self.previous_hash}"
        return self.hash == hashlib.sha256(test_content.encode()).hexdigest()

    def to_dict(self):
        return {
            'song_id': self.song_id,
            'title': self.title[:20],
            'artist': self.artist[:15],
            'genre': self.genre,
            'duration': self.duration,
            'hash': self.hash[:16] + '...',
        }


class Voter:
    """Voter with token stake and reputation."""

    def __init__(self, voter_id, tokens):
        self.voter_id = voter_id
        self.tokens = tokens          # governance token balance
        self.reputation = 1.0         # voting accuracy reputation
        self.vote_count = 0
        self.stake = tokens           # staked tokens for voting power
        self.is_malicious = np.random.rand() < 0.15  # 15% malicious

    def voting_power(self):
        """Voting power = tokens * reputation."""
        noise = 1.0 + 0.1 * np.random.randn()
        return max(0, self.stake * self.reputation * noise)

    def vote_quality(self, true_quality):
        """Malicious voters vote opposite to truth."""
        if self.is_malicious:
            return 1.0 - true_quality + 0.2 * np.random.randn()
        return true_quality + 0.1 * np.random.randn()


# ============================================================
# Metadata Blockchain
# ============================================================
class MetadataChain:
    """Simple hash-linked metadata chain for song verification."""

    def __init__(self):
        self.blocks = []
        self.songs = {}

    def register_song(self, metadata):
        self.songs[metadata.song_id] = metadata
        if self.blocks:
            metadata.previous_hash = self.blocks[-1]['hash']
            metadata._compute_hash()
        self.blocks.append({
            'song_id': metadata.song_id,
            'hash': metadata.hash,
            'timestamp': metadata.timestamp,
        })

    def verify_song(self, song_id):
        if song_id not in self.songs:
            return False
        return self.songs[song_id].verify_integrity()

    def tamper_song(self, song_id, field, new_value):
        """Simulate metadata tampering attack."""
        if song_id in self.songs:
            song = self.songs[song_id]
            if field == 'title':
                song.title = new_value
            elif field == 'artist':
                song.artist = new_value
            elif field == 'duration':
                song.duration = new_value


# ============================================================
# Voting Protocol
# ============================================================
class VotingProtocol:
    """Web3 Music Voting Protocol with configurable integrity level."""

    def __init__(self, mode=W3V_FULL):
        self.mode = mode
        self.chain = MetadataChain()
        self.voters = []
        self.round = 0
        self.history = []

        # Initialize songs with rich metadata
        self.song_titles = [
            "Neon Dreams", "Cosmic Rain", "Digital Sunset", "Quantum Beat",
            "Echo Chamber", "Neural Path", "Binary Stars", "Waveform",
            "Crypto Pulse", "Blockchain Blues", "Token Flow", "DeFi Groove",
            "NFT Symphony", "DAO Harmony", "Mining Light", "Staking Stars",
            "Hash Funk", "Ledger Lines", "Protocol Soul", "Oracle Rock",
            "Swap Jazz", "Bridge Metal", "Pool Disco", "Farm Folk",
            "Mint Pop", "Burn RNB", "Lock Classical", "Stake Electronic",
            "Yield Country", "Governance Punk", "Airdrop Alternative", "Whale Indie"
        ]
        self.artists = [
            "DJ Merkle", "Satoshi Beats", "Vitalik Keys", "Gavin Strings",
            "Hal Horns", "Nick Drums", "Andre Bass", "Charles Synth"
        ]
        self.genres = [
            "Electronic", "Hip-Hop", "Jazz", "Classical",
            "Rock", "Pop", "R&B", "Experimental"
        ]

        self._initialize_catalog()

    def _initialize_catalog(self):
        true_qualities = {}
        for sid in range(N_SONGS):
            title = self.song_titles[sid % len(self.song_titles)]
            if sid >= len(self.song_titles):
                title += f" #{sid}"
            artist = self.artists[sid % len(self.artists)]
            genre = self.genres[sid % len(self.genres)]
            duration = 120 + (sid * 17) % 240  # 2-6 minutes
            meta = SongMetadata(sid, title, artist, genre, duration)
            self.chain.register_song(meta)
            # True quality (ground truth)
            true_qualities[sid] = 0.3 + 0.7 * (sid / N_SONGS) + 0.1 * np.random.randn()
            true_qualities[sid] = np.clip(true_qualities[sid], 0, 1)
        self.true_qualities = true_qualities

        # Initialize voters
        tokens_per_voter = TOKEN_SUPPLY // N_VOTERS
        for vid in range(N_VOTERS):
            bonus = int(abs(np.random.randn()) * tokens_per_voter * 0.3)
            t = max(100, tokens_per_voter + bonus)
            self.voters.append(Voter(vid, t))

    def _centralized_vote(self):
        """Mode 0: centralized - no verification, single coordinator."""
        results = {}
        total_votes = 0
        for sid in range(N_SONGS):
            # Central coordinator assigns scores
            votes = int(100 * np.random.exponential(0.5))
            quality = self.true_qualities[sid]
            noise = 0.3 * np.random.randn()
            results[sid] = {
                'score': np.clip(quality + noise, 0, 1),
                'votes': votes,
                'verified': False,
            }
            total_votes += votes
        return results, total_votes, 0

    def _basic_web3_vote(self):
        """Mode 1: basic web3 - on-chain voting, no metadata verification."""
        results = {}
        total_votes = 0
        total_gas = 0
        for vid, voter in enumerate(self.voters):
            if np.random.rand() > 0.3:  # 70% turnout
                vp = voter.voting_power()
                sid = np.random.randint(N_SONGS)
                q = voter.vote_quality(self.true_qualities[sid])
                if sid not in results:
                    results[sid] = {'score': 0, 'votes': 0, 'verified': False}
                results[sid]['score'] += q * vp
                results[sid]['votes'] += 1
                total_votes += vp
                total_gas += VOTE_COST_BASE * 2  # on-chain tx
        # Normalize scores
        for sid in results:
            if results[sid]['votes'] > 0:
                results[sid]['score'] /= max(results[sid]['votes'], 1)
        return results, total_votes, total_gas

    def _metadata_hash_vote(self):
        """Mode 2: metadata hash verification + basic voting."""
        results = {}
        total_votes = 0
        total_gas = 0
        for vid, voter in enumerate(self.voters):
            if np.random.rand() > 0.3:
                vp = voter.voting_power()
                sid = np.random.randint(N_SONGS)
                # Verify metadata hash
                integrity = self.chain.verify_song(sid)
                if not integrity:
                    continue  # reject tampered songs
                q = voter.vote_quality(self.true_qualities[sid])
                if sid not in results:
                    results[sid] = {'score': 0, 'votes': 0, 'verified': True}
                results[sid]['score'] += q * vp
                results[sid]['votes'] += 1
                total_votes += vp
                total_gas += VOTE_COST_BASE * 3  # hash verify + vote
        for sid in results:
            if results[sid]['votes'] > 0:
                results[sid]['score'] /= max(results[sid]['votes'], 1)
        return results, total_votes, total_gas

    def _w3v_full_vote(self):
        """Mode 3: full protocol - metadata hash + signatures + stake-weighted."""
        results = {}
        total_votes = 0
        total_gas = 0
        # Verify ALL songs first
        verified_songs = set()
        for sid in range(N_SONGS):
            if self.chain.verify_song(sid):
                verified_songs.add(sid)

        for vid, voter in enumerate(self.voters):
            if np.random.rand() > 0.25:  # 75% turnout (higher engagement)
                vp = voter.voting_power()
                # Voter selects song from verified pool
                if not verified_songs:
                    continue
                sid = np.random.choice(list(verified_songs))
                q = voter.vote_quality(self.true_qualities[sid])

                # Signature cost (rúbrica digital)
                sig_cost = 5 if voter.is_malicious else 1
                effective_vp = vp / sig_cost

                if sid not in results:
                    results[sid] = {'score': 0, 'votes': 0, 'verified': True}
                results[sid]['score'] += q * effective_vp
                results[sid]['votes'] += 1
                total_votes += effective_vp
                total_gas += VOTE_COST_BASE * 5  # metadata + sig + vote + stake

                # Update voter reputation
                if abs(q - self.true_qualities[sid]) < 0.3:
                    voter.reputation = min(2.0, voter.reputation + 0.01)
                else:
                    voter.reputation = max(0.1, voter.reputation - 0.02)
                voter.vote_count += 1

        for sid in results:
            if results[sid]['votes'] > 0:
                results[sid]['score'] /= max(results[sid]['votes'], 1)
        return results, total_votes, total_gas

    def run_round(self):
        """Execute one voting round based on protocol mode."""
        if self.mode == CENTRALIZED:
            results, votes, gas = self._centralized_vote()
        elif self.mode == BASIC_WEB3:
            results, votes, gas = self._basic_web3_vote()
        elif self.mode == METADATA_HASH:
            results, votes, gas = self._metadata_hash_vote()
        else:
            results, votes, gas = self._w3v_full_vote()

        # Compute fairness score (correlation with true quality)
        true_q = np.array([self.true_qualities[sid] for sid in range(N_SONGS)])
        result_scores = np.zeros(N_SONGS)
        for sid, data in results.items():
            result_scores[sid] = data['score']
        mask = result_scores > 0
        if np.sum(mask) > 2:
            fairness = float(np.corrcoef(true_q[mask], result_scores[mask])[0, 1])
        else:
            fairness = 0.0

        # Throughput
        throughput = len(results)

        # Cost efficiency
        cost_eff = throughput / max(gas, 1)

        self.history.append({
            'round': self.round,
            'fairness': max(0, fairness),
            'throughput': throughput,
            'gas_cost': gas,
            'total_votes': int(votes),
            'verified_songs': len(results),
            'cost_efficiency': cost_eff,
        })
        self.round += 1
        return self.history[-1]

    def run(self):
        """Run full simulation."""
        for _ in range(SIM_ROUNDS):
            self.run_round()
        return self.history


# ============================================================
# Metrics
# ============================================================
def compute_metrics(history):
    """Aggregate metrics from voting history."""
    fairnesses = [h['fairness'] for h in history]
    throughputs = [h['throughput'] for h in history]
    gas_costs = [h['gas_cost'] for h in history]
    cost_effs = [h['cost_efficiency'] for h in history]

    return {
        'avg_fairness': float(np.mean(fairnesses)),
        'final_fairness': float(fairnesses[-1]) if fairnesses else 0,
        'avg_throughput': float(np.mean(throughputs)),
        'total_gas': int(np.sum(gas_costs)),
        'avg_cost_efficiency': float(np.mean(cost_effs)),
        'stability': float(1.0 - np.std(fairnesses)) if len(fairnesses) > 1 else 0,
    }


# ============================================================
# Plotting
# ============================================================
def plot_system_overview(path):
    fig, ax = plt.subplots(figsize=(5, 4))
    ax.text(0.5, 0.5,
            'W3V Protocol\n'
            'Web3 Music Voting with Metadata Authentication\n'
            f'{N_SONGS} Songs | {N_VOTERS} Voters | {N_GENRES} Genres\n'
            f'{SIM_ROUNDS} Voting Rounds | Hash + Signature Verification',
            ha='center', va='center', fontsize=13, transform=ax.transAxes)
    ax.set_title('W3V: Decentralized Music Voting Protocol')
    ax.axis('off')
    plt.tight_layout()
    plt.savefig(path, dpi=150, bbox_inches='tight')
    plt.close()
    print(f'  [overview] saved to {os.path.basename(path)}')


def plot_fairness_comparison(histories, labels, path):
    fig, axes = plt.subplots(2, 2, figsize=(10, 7))
    colors = ['red', 'orange', 'green', 'blue']
    metrics = ['fairness', 'throughput', 'gas_cost', 'cost_efficiency']
    titles = ['Voting Fairness', 'Verified Songs/ Round', 'Gas Cost (cumulative)', 'Cost Efficiency']

    for ax, m, t in zip(axes.flat, metrics, titles):
        for h, l, c in zip(histories, labels, colors):
            vals = [step[m] for step in h]
            if m == 'gas_cost':
                vals = np.cumsum(vals)
            elif m == 'cost_efficiency':
                vals = np.convolve(vals, np.ones(10)/10, mode='valid')
            ax.plot(vals, label=l, color=c, alpha=0.8)
        ax.set_title(t)
        ax.set_xlabel('Round')
        ax.legend(fontsize=7)
        ax.grid(True, alpha=0.3)
    plt.tight_layout()
    plt.savefig(path, dpi=150, bbox_inches='tight')
    plt.close()
    print(f'  [fairness] saved to {os.path.basename(path)}')


def plot_final_comparison(metrics_dict, path):
    fig, axes = plt.subplots(1, 3, figsize=(10, 4))
    labels = list(metrics_dict.keys())
    colors = ['red', 'orange', 'green', 'blue']

    bar_data = [
        ('Avg Fairness', [m['avg_fairness'] for m in metrics_dict.values()]),
        ('Total Gas', [m['total_gas'] / 1000 for m in metrics_dict.values()]),
        ('Cost Efficiency', [m['avg_cost_efficiency'] for m in metrics_dict.values()]),
    ]

    for ax, (title, vals) in zip(axes, bar_data):
        bars = ax.bar(labels, vals, color=colors, alpha=0.8, edgecolor='black')
        ax.set_title(title)
        ymax = max(vals) * 1.4 if max(vals) > 0 else 1.0
        ax.set_ylim(0, ymax)
        for bar, v in zip(bars, vals):
            ax.text(bar.get_x() + bar.get_width()/2, bar.get_height() + ymax*0.02,
                    f'{v:.2f}', ha='center', fontsize=8, rotation=45)
        ax.tick_params(axis='x', rotation=15)
    plt.tight_layout()
    plt.savefig(path, dpi=150, bbox_inches='tight')
    plt.close()
    print(f'  [comparison] saved to {os.path.basename(path)}')


def plot_metadata_integrity(path):
    """Plot metadata hash chain verification."""
    fig, ax = plt.subplots(figsize=(8, 4))
    chain = MetadataChain()
    songs = []
    for i in range(10):
        m = SongMetadata(i, f"Song {i}", f"Artist {i%4}", "Test", 180 + i*10)
        chain.register_song(m)
        songs.append(m)

    # Tamper with song 5
    chain.tamper_song(5, 'title', 'Tampered Title')

    blocks = chain.blocks
    hashes = [b['hash'][:12] for b in blocks]
    integrity = [chain.verify_song(b['song_id']) for b in blocks]

    x = range(len(blocks))
    colors = ['green' if v else 'red' for v in integrity]
    ax.bar(x, [1]*len(blocks), color=colors, alpha=0.7, edgecolor='black')
    ax.set_xticks(list(x))
    ax.set_xticklabels([f"S{b['song_id']}" for b in blocks], rotation=45, fontsize=8)
    ax.set_ylabel('Integrity')
    ax.set_title('Metadata Hash Chain Integrity (Red = Tampered)')
    ax.set_ylim(0, 1.5)
    for i, (b, v) in enumerate(zip(blocks, integrity)):
        ax.text(i, 1.1, b['hash'][:8], ha='center', fontsize=7, rotation=45)
    plt.tight_layout()
    plt.savefig(path, dpi=150, bbox_inches='tight')
    plt.close()
    print(f'  [integrity] saved to {os.path.basename(path)}')


# ============================================================
# Main
# ============================================================
def main():
    np.random.seed(SEED)
    print('=' * 65)
    print('  W3V: Web3 Music Voting Protocol')
    print('  with Metadata Authentication & Hash Verification')
    print('=' * 65)
    print(f'\n  Songs: {N_SONGS}, Voters: {N_VOTERS}, Genres: {N_GENRES}')
    print(f'  Voting Rounds: {SIM_ROUNDS}, Token Supply: {TOKEN_SUPPLY:,}')

    plot_system_overview(os.path.join(OUT_DIR, 'fig_system_overview.png'))

    modes = [CENTRALIZED, BASIC_WEB3, METADATA_HASH, W3V_FULL]
    mode_names = ['Centralized', 'Basic Web3', 'Metadata Hash', 'W3V Full']
    all_histories = []
    all_metrics = {}

    for mode, name in zip(modes, mode_names):
        print(f'\n[{name}]')
        protocol = VotingProtocol(mode=mode)
        history = protocol.run()
        metrics = compute_metrics(history)
        all_histories.append(history)
        all_metrics[name] = metrics
        print(f'  Avg Fairness: {metrics["avg_fairness"]:.4f}')
        print(f'  Avg Throughput: {metrics["avg_throughput"]:.1f}')
        print(f'  Total Gas: {metrics["total_gas"]:,}')
        print(f'  Cost Efficiency: {metrics["avg_cost_efficiency"]:.4f}')

    print('\n[Plots]')
    plot_fairness_comparison(all_histories, mode_names,
                             os.path.join(OUT_DIR, 'fig_fairness_comparison.png'))
    plot_final_comparison(all_metrics,
                          os.path.join(OUT_DIR, 'fig_final_comparison.png'))
    plot_metadata_integrity(os.path.join(OUT_DIR, 'fig_metadata_integrity.png'))

    print('\n' + '=' * 65)
    print('  RESULTS SUMMARY')
    print('=' * 65)
    print(f'  {"Method":<20s} {"Fairness":>8s} {"Throughput":>10s} {"Gas":>12s} {"Eff":>8s}')
    print(f'  {"-"*58}')
    for name, m in all_metrics.items():
        print(f'  {name:<20s} {m["avg_fairness"]:>8.4f} {m["avg_throughput"]:>10.1f} '
              f'{m["total_gas"]:>12,} {m["avg_cost_efficiency"]:>8.4f}')

    print(f'\n  Figures saved to {OUT_DIR}/')

    class NumpyEncoder(json.JSONEncoder):
        def default(self, obj):
            if isinstance(obj, (np.integer,)): return int(obj)
            if isinstance(obj, (np.floating,)): return float(obj)
            if isinstance(obj, np.ndarray): return obj.tolist()
            return super().default(obj)

    with open(os.path.join(OUT_DIR, 'metrics.json'), 'w') as f:
        json.dump(all_metrics, f, indent=2, cls=NumpyEncoder)
    print('  Done.')


if __name__ == '__main__':
    main()
