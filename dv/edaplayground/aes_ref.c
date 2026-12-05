/* AES-128/256 reference model (FIPS-197), byte-oriented, written for clarity.
 * Used as the UVM scoreboard's golden model through DPI-C (see dpi_aes below),
 * and standalone by test_aes_ref.c against the FIPS-197 Appendix C vectors. */
#include <stdint.h>
#include <string.h>
/* ---- aes_ref.h (inlined) ---- */
#include <stdint.h>

/* One AES block. encrypt=1/0, key_bytes = 16 or 32, byte arrays in FIPS-197 order. */
void aes_ref_block(int encrypt, int key_bytes, const uint8_t *key, const uint8_t in[16], uint8_t out[16]);

/* DPI-C wrapper; vectors use the svBitVecVal layout (word 0 = bits [31:0]). */
void dpi_aes(int encdec, int keylen, const uint32_t *key, const uint32_t *block, uint32_t *result);


static uint8_t sbox[256], inv_sbox[256];
static int tables_ready = 0;

static uint8_t xtime(uint8_t x) { return (uint8_t)((x << 1) ^ ((x & 0x80) ? 0x1b : 0)); }

static uint8_t gmul(uint8_t a, uint8_t b) {
    uint8_t p = 0;
    while (b) {
        if (b & 1) p ^= a;
        a = xtime(a);
        b >>= 1;
    }
    return p;
}

/* S-box from its definition: multiplicative inverse in GF(2^8), then the affine map. */
static void build_tables(void) {
    for (int x = 0; x < 256; x++) {
        uint8_t inv = 0;
        if (x)
            for (int y = 1; y < 256; y++)
                if (gmul((uint8_t)x, (uint8_t)y) == 1) { inv = (uint8_t)y; break; }
        uint8_t s = inv;
        for (int i = 1; i <= 4; i++) s ^= (uint8_t)((inv << i) | (inv >> (8 - i)));
        s ^= 0x63;
        sbox[x] = s;
        inv_sbox[s] = (uint8_t)x;
    }
    tables_ready = 1;
}

/* Key expansion: nk = 4 or 8 words, nr = 10 or 14 rounds, w = 4*(nr+1) words. */
static void expand_key(const uint8_t *key, int nk, int nr, uint8_t w[][4]) {
    uint8_t rcon = 1;
    for (int i = 0; i < nk; i++) memcpy(w[i], key + 4 * i, 4);
    for (int i = nk; i < 4 * (nr + 1); i++) {
        uint8_t t[4];
        memcpy(t, w[i - 1], 4);
        if (i % nk == 0) {
            uint8_t t0 = t[0];
            t[0] = sbox[t[1]] ^ rcon; t[1] = sbox[t[2]]; t[2] = sbox[t[3]]; t[3] = sbox[t0];
            rcon = xtime(rcon);
        } else if (nk > 6 && i % nk == 4) {
            for (int j = 0; j < 4; j++) t[j] = sbox[t[j]];
        }
        for (int j = 0; j < 4; j++) w[i][j] = w[i - nk][j] ^ t[j];
    }
}

/* State is column-major: s[c*4 + r], i.e. the input byte order. */
static void add_round_key(uint8_t *s, uint8_t w[][4], int round) {
    for (int c = 0; c < 4; c++)
        for (int r = 0; r < 4; r++) s[c * 4 + r] ^= w[round * 4 + c][r];
}

static void shift_rows(uint8_t *s, int inverse) {
    uint8_t t[16];
    for (int c = 0; c < 4; c++)
        for (int r = 0; r < 4; r++) {
            int src = inverse ? (c - r + 4) % 4 : (c + r) % 4;
            t[c * 4 + r] = s[src * 4 + r];
        }
    memcpy(s, t, 16);
}

static void mix_columns(uint8_t *s, int inverse) {
    static const uint8_t f[4] = {2, 3, 1, 1}, g[4] = {14, 11, 13, 9};
    const uint8_t *m = inverse ? g : f;
    for (int c = 0; c < 4; c++) {
        uint8_t a[4], b[4];
        memcpy(a, s + 4 * c, 4);
        for (int r = 0; r < 4; r++)
            b[r] = gmul(a[0], m[(4 - r) % 4]) ^ gmul(a[1], m[(5 - r) % 4]) ^
                   gmul(a[2], m[(6 - r) % 4]) ^ gmul(a[3], m[(7 - r) % 4]);
        memcpy(s + 4 * c, b, 4);
    }
}

void aes_ref_block(int encrypt, int key_bytes, const uint8_t *key, const uint8_t in[16], uint8_t out[16]) {
    if (!tables_ready) build_tables();
    int nk = key_bytes / 4, nr = nk + 6;
    uint8_t w[60][4], s[16];
    expand_key(key, nk, nr, w);
    memcpy(s, in, 16);
    if (encrypt) {
        add_round_key(s, w, 0);
        for (int round = 1; round <= nr; round++) {
            for (int i = 0; i < 16; i++) s[i] = sbox[s[i]];
            shift_rows(s, 0);
            if (round != nr) mix_columns(s, 0);
            add_round_key(s, w, round);
        }
    } else {
        add_round_key(s, w, nr);
        for (int round = nr - 1; round >= 0; round--) {
            shift_rows(s, 1);
            for (int i = 0; i < 16; i++) s[i] = inv_sbox[s[i]];
            add_round_key(s, w, round);
            if (round != 0) mix_columns(s, 1);
        }
    }
    memcpy(out, s, 16);
}

/* ---- DPI-C entry point ------------------------------------------------------
 * SV:  import "DPI-C" function void dpi_aes(input int encdec, input int keylen,
 *          input bit [255:0] key, input bit [127:0] block, output bit [127:0] result);
 * encdec = 1 encrypt (secworks CONFIG bit 0), keylen = 1 for 256-bit (CONFIG bit 1).
 * A 128-bit key sits in key[255:128], as in the secworks core.
 * svBitVecVal word 0 holds bits [31:0], so byte 0 (MSB) is in the last word. */
static void vec_to_bytes(const uint32_t *v, int nbits, uint8_t *b) {
    int nbytes = nbits / 8;
    for (int i = 0; i < nbytes; i++) {
        int bit = nbits - 8 * (i + 1);
        b[i] = (uint8_t)(v[bit / 32] >> (bit % 32));
    }
}

static void bytes_to_vec(const uint8_t *b, int nbits, uint32_t *v) {
    memset(v, 0, nbits / 8);
    for (int i = 0; i < nbits / 8; i++) {
        int bit = nbits - 8 * (i + 1);
        v[bit / 32] |= (uint32_t)b[i] << (bit % 32);
    }
}

void dpi_aes(int encdec, int keylen, const uint32_t *key, const uint32_t *block, uint32_t *result) {
    uint8_t k[32], in[16], out[16];
    vec_to_bytes(key, 256, k);
    vec_to_bytes(block, 128, in);
    aes_ref_block(encdec, keylen ? 32 : 16, k, in, out);
    bytes_to_vec(out, 128, result);
}
