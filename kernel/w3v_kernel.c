/**
 * w3v_kernel.c -- Web3 Music Voting Protocol Reference Kernel
 *
 * Implements core voting logic with:
 *   - SHA-256 hash verification for song metadata
 *   - Stake-weighted voting with reputation
 *   - Malicious voter detection
 *
 * Build: gcc -o w3v_kernel w3v_kernel.c -lcrypto -lm
 */

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <math.h>
#include <time.h>
#include <openssl/sha.h>

/* ============================================================
 * Configuration
 * ============================================================ */
#define N_SONGS          64
#define N_VOTERS         100
#define SIM_ROUNDS       200
#define TOKEN_SUPPLY     1000000
#define VOTE_COST_BASE   1
#define HASH_STR_LEN     65

/* Protocol modes */
#define MODE_CENTRALIZED  0
#define MODE_BASIC_WEB3   1
#define MODE_HASH_VERIFY  2
#define MODE_W3V_FULL     3

/* ============================================================
 * Data Structures
 * ============================================================ */
typedef struct {
    int    song_id;
    char   title[64];
    char   artist[32];
    int    genre;
    double duration;
    char   hash[HASH_STR_LEN];
    char   prev_hash[HASH_STR_LEN];
} SongMetadata;

typedef struct {
    int    voter_id;
    double tokens;
    double reputation;
    int    vote_count;
    double stake;
    int    is_malicious;
} Voter;

typedef struct {
    double fairness;
    int    throughput;
    long   gas_cost;
    double cost_efficiency;
    int    total_votes;
    int    verified_songs;
} RoundResult;

/* ============================================================
 * SHA-256 Utility
 * ============================================================ */
void compute_hash(const char *input, char *output) {
    unsigned char hash[SHA256_DIGEST_LENGTH];
    SHA256((unsigned char *)input, strlen(input), hash);
    for (int i = 0; i < SHA256_DIGEST_LENGTH; i++) {
        sprintf(output + i * 2, "%02x", hash[i]);
    }
    output[HASH_STR_LEN - 1] = '\0';
}

double true_qualities[N_SONGS];
SongMetadata songs[N_SONGS];

/* ============================================================
 * Song Initialization
 * ============================================================ */
static const char *song_titles[] = {
    "Neon Dreams", "Cosmic Rain", "Digital Sunset", "Quantum Beat",
    "Echo Chamber", "Neural Path", "Binary Stars", "Waveform",
    "Crypto Pulse", "Blockchain Blues", "Token Flow", "DeFi Groove",
    "NFT Symphony", "DAO Harmony", "Mining Light", "Staking Stars",
    "Hash Funk", "Ledger Lines", "Protocol Soul", "Oracle Rock",
    "Swap Jazz", "Bridge Metal", "Pool Disco", "Farm Folk",
    "Mint Pop", "Burn RNB", "Lock Classical", "Stake Electronic",
    "Yield Country", "Governance Punk", "Airdrop Alternative", "Whale Indie"
};

static const char *artists[] = {
    "DJ Merkle", "Satoshi Beats", "Vitalik Keys", "Gavin Strings",
    "Hal Horns", "Nick Drums", "Andre Bass", "Charles Synth"
};

void init_songs(void) {
    int ntitles = sizeof(song_titles) / sizeof(song_titles[0]);
    int nartists = sizeof(artists) / sizeof(artists[0]);
    char input[512];

    for (int i = 0; i < N_SONGS; i++) {
        songs[i].song_id = i;
        snprintf(songs[i].title, sizeof(songs[i].title), "%s",
                 song_titles[i % ntitles]);
        snprintf(songs[i].artist, sizeof(songs[i].artist), "%s",
                 artists[i % nartists]);
        songs[i].genre = i % 8;
        songs[i].duration = 120 + (i * 17) % 240;
        strcpy(songs[i].prev_hash, i == 0 ? "00000000000000000000000000000000"
                                          : songs[i-1].hash);

        snprintf(input, sizeof(input), "%d%s%s%d%f%s",
                 songs[i].song_id, songs[i].title, songs[i].artist,
                 songs[i].genre, songs[i].duration, songs[i].prev_hash);
        compute_hash(input, songs[i].hash);

        /* True quality */
        true_qualities[i] = fmax(0, fmin(1,
            0.3 + 0.7 * (double)i / N_SONGS + 0.1 * randn()));
    }
}

/* ============================================================
 * Voter Initialization
 * ============================================================ */
Voter voters[N_VOTERS];

void init_voters(void) {
    int tokens_per_voter = TOKEN_SUPPLY / N_VOTERS;
    for (int i = 0; i < N_VOTERS; i++) {
        voters[i].voter_id = i;
        voters[i].tokens = fmax(100,
            tokens_per_voter + (int)(fabs(randn()) * tokens_per_voter * 0.3));
        voters[i].reputation = 1.0;
        voters[i].vote_count = 0;
        voters[i].stake = voters[i].tokens;
        voters[i].is_malicious = ((double)rand() / RAND_MAX) < 0.15;
    }
}

/* ============================================================
 * Cryptographic Verification
 * ============================================================ */
int verify_song(SongMetadata *song) {
    char input[512];
    char computed_hash[HASH_STR_LEN];
    snprintf(input, sizeof(input), "%d%s%s%d%f%s",
             song->song_id, song->title, song->artist,
             song->genre, song->duration, song->prev_hash);
    compute_hash(input, computed_hash);
    return strcmp(computed_hash, song->hash) == 0;
}

/* ============================================================
 * Voting Simulation
 * ============================================================ */
RoundResult simulate_round(int mode) {
    RoundResult result = {0, 0, 0, 0.0, 0, 0};
    double *scores = calloc(N_SONGS, sizeof(double));
    int *vote_counts = calloc(N_SONGS, sizeof(int));

    if (mode == MODE_CENTRALIZED) {
        /* Central coordinator assigns all scores */
        for (int i = 0; i < N_SONGS; i++) {
            double noise = 0.3 * randn();
            scores[i] = fmax(0, fmin(1, true_qualities[i] + noise));
            vote_counts[i] = (int)(100 * (-log((double)rand() / RAND_MAX) * 0.5));
            result.total_votes += vote_counts[i];
        }
        result.throughput = N_SONGS;
        result.verified_songs = N_SONGS;
    }
    else if (mode == MODE_BASIC_WEB3) {
        for (int v = 0; v < N_VOTERS; v++) {
            if ((double)rand() / RAND_MAX > 0.3) {
                double vp = voters[v].stake * voters[v].reputation *
                            (1.0 + 0.1 * randn());
                int sid = rand() % N_SONGS;
                double q_vote = voters[v].is_malicious
                    ? (1.0 - true_qualities[sid] + 0.2 * randn())
                    : (true_qualities[sid] + 0.1 * randn());
                scores[sid] += q_vote * fmax(0, vp);
                vote_counts[sid]++;
                result.total_votes += (int)vp;
                result.gas_cost += VOTE_COST_BASE * 2;
            }
        }
    }
    else if (mode == MODE_HASH_VERIFY) {
        for (int v = 0; v < N_VOTERS; v++) {
            if ((double)rand() / RAND_MAX > 0.3) {
                double vp = voters[v].stake * voters[v].reputation *
                            (1.0 + 0.1 * randn());
                int sid = rand() % N_SONGS;
                if (!verify_song(&songs[sid])) continue;
                double q_vote = voters[v].is_malicious
                    ? (1.0 - true_qualities[sid] + 0.2 * randn())
                    : (true_qualities[sid] + 0.1 * randn());
                scores[sid] += q_vote * fmax(0, vp);
                vote_counts[sid]++;
                result.total_votes += (int)vp;
                result.gas_cost += VOTE_COST_BASE * 3;
            }
        }
    }
    else if (mode == MODE_W3V_FULL) {
        for (int v = 0; v < N_VOTERS; v++) {
            if ((double)rand() / RAND_MAX > 0.25) {
                double vp = voters[v].stake * voters[v].reputation *
                            (1.0 + 0.1 * randn());
                int sid = rand() % N_SONGS;
                if (!verify_song(&songs[sid])) continue;
                double q_vote = voters[v].is_malicious
                    ? (1.0 - true_qualities[sid] + 0.2 * randn())
                    : (true_qualities[sid] + 0.1 * randn());
                double sig_cost = voters[v].is_malicious ? 5.0 : 1.0;
                double eff_vp = vp / sig_cost;
                scores[sid] += q_vote * fmax(0, eff_vp);
                vote_counts[sid]++;
                result.total_votes += (int)eff_vp;
                result.gas_cost += VOTE_COST_BASE * 5;

                /* Reputation update */
                double err = fabs(q_vote - true_qualities[sid]);
                if (err < 0.3)
                    voters[v].reputation = fmin(2.0, voters[v].reputation + 0.01);
                else
                    voters[v].reputation = fmax(0.1, voters[v].reputation - 0.02);
                voters[v].vote_count++;
            }
        }
    }

    /* Compute fairness (correlation) */
    int n_valid = 0;
    for (int i = 0; i < N_SONGS; i++) {
        if (vote_counts[i] > 0) {
            scores[i] /= vote_counts[i];
            n_valid++;
        }
    }
    if (n_valid > 2) {
        double mean_true = 0, mean_score = 0;
        for (int i = 0; i < N_SONGS; i++) {
            if (vote_counts[i] > 0) {
                mean_true += true_qualities[i];
                mean_score += scores[i];
            }
        }
        mean_true /= n_valid;
        mean_score /= n_valid;
        double num = 0, den_t = 0, den_s = 0;
        for (int i = 0; i < N_SONGS; i++) {
            if (vote_counts[i] > 0) {
                double dt = true_qualities[i] - mean_true;
                double ds = scores[i] - mean_score;
                num += dt * ds;
                den_t += dt * dt;
                den_s += ds * ds;
            }
        }
        result.fairness = fmax(0, num / sqrt(den_t * den_s));
    }

    /* Throughput */
    for (int i = 0; i < N_SONGS; i++)
        if (vote_counts[i] > 0) result.throughput++;

    result.verified_songs = n_valid;
    result.cost_efficiency = result.throughput / fmax(1, result.gas_cost);

    free(scores);
    free(vote_counts);
    return result;
}

/* ============================================================
 * Main
 * ============================================================ */
int main(void) {
    srand(time(NULL));
    printf("W3V Kernel -- Web3 Music Voting Protocol\n");
    printf("========================================\n\n");

    init_songs();
    init_voters();

    int modes[] = {MODE_CENTRALIZED, MODE_BASIC_WEB3,
                   MODE_HASH_VERIFY, MODE_W3V_FULL};
    const char *mode_names[] = {"Centralized", "Basic Web3",
                                 "Metadata Hash", "W3V Full"};

    printf("%-20s %8s %10s %12s %10s\n",
           "Method", "Fairness", "Throughput", "Gas", "Efficiency");
    printf("------------------------------------------------------------\n");

    for (int m = 0; m < 4; m++) {
        double avg_fairness = 0;
        int avg_throughput = 0;
        long total_gas = 0;
        double avg_eff = 0;

        for (int r = 0; r < SIM_ROUNDS; r++) {
            RoundResult res = simulate_round(modes[m]);
            avg_fairness += res.fairness;
            avg_throughput += res.throughput;
            total_gas += res.gas_cost;
            avg_eff += res.cost_efficiency;
        }
        avg_fairness /= SIM_ROUNDS;
        avg_throughput /= SIM_ROUNDS;
        avg_eff /= SIM_ROUNDS;

        printf("%-20s %8.4f %10d %12ld %10.4f\n",
               mode_names[m], avg_fairness, avg_throughput, total_gas, avg_eff);
    }

    return 0;
}

/* Dummy Box-Muller for platforms without erand48 */
static double randn(void) {
    static int has_spare = 0;
    static double spare;
    if (has_spare) {
        has_spare = 0;
        return spare;
    }
    double u, v, s;
    do {
        u = 2.0 * (double)rand() / RAND_MAX - 1.0;
        v = 2.0 * (double)rand() / RAND_MAX - 1.0;
        s = u * u + v * v;
    } while (s >= 1.0 || s == 0);
    s = sqrt(-2.0 * log(s) / s);
    spare = v * s;
    has_spare = 1;
    return u * s;
}
