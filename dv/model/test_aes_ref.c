/* Checks aes_ref.c against FIPS-197 Appendix C (AES-128, AES-256), NIST SP 800-38A
 * ECB vectors (F.1.1/F.1.5), both directions, and the DPI word-order wrapper. */
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "aes_ref.h"

static void hex(const char *s, uint8_t *b, int n) {
    for (int i = 0; i < n; i++) sscanf(s + 2 * i, "%2hhx", &b[i]);
}

static int fails = 0;

static void check(const char *name, int kbytes, const char *key, const char *pt, const char *ct) {
    uint8_t k[32] = {0}, p[16], c[16], out[16];
    hex(key, k, kbytes); hex(pt, p, 16); hex(ct, c, 16);
    aes_ref_block(1, kbytes, k, p, out);
    int e = memcmp(out, c, 16) != 0;
    aes_ref_block(0, kbytes, k, c, out);
    int d = memcmp(out, p, 16) != 0;
    printf("%-22s encrypt %s  decrypt %s\n", name, e ? "FAIL" : "ok", d ? "FAIL" : "ok");
    fails += e + d;
}

int main(void) {
    check("FIPS-197 C.1 AES-128", 16, "000102030405060708090a0b0c0d0e0f",
          "00112233445566778899aabbccddeeff", "69c4e0d86a7b0430d8cdb78070b4c55a");
    check("FIPS-197 C.3 AES-256", 32, "000102030405060708090a0b0c0d0e0f101112131415161718191a1b1c1d1e1f",
          "00112233445566778899aabbccddeeff", "8ea2b7ca516745bfeafc49904b496089");
    check("SP800-38A F.1.1 #1", 16, "2b7e151628aed2a6abf7158809cf4f3c",
          "6bc1bee22e409f96e93d7e117393172a", "3ad77bb40d7a3660a89ecaf32466ef97");
    check("SP800-38A F.1.5 #1", 32, "603deb1015ca71be2b73aef0857d77811f352c073b6108d72d9810a30914dff4",
          "6bc1bee22e409f96e93d7e117393172a", "f3eed1bdb5d2a03c064b5a7e3db181f8");

    /* DPI layout: 128-bit key in key[255:128]; word 0 = bits [31:0]. */
    uint32_t key[8] = {0}, blk[4], res[4];
    key[7] = 0x00010203; key[6] = 0x04050607; key[5] = 0x08090a0b; key[4] = 0x0c0d0e0f;
    blk[3] = 0x00112233; blk[2] = 0x44556677; blk[1] = 0x8899aabb; blk[0] = 0xccddeeff;
    dpi_aes(1, 0, key, blk, res);
    int ok = res[3] == 0x69c4e0d8 && res[2] == 0x6a7b0430 && res[1] == 0xd8cdb780 && res[0] == 0x70b4c55a;
    printf("%-22s %s\n", "DPI word order", ok ? "ok" : "FAIL");
    fails += !ok;
    printf(fails ? "MODEL_FAIL %d\n" : "MODEL_PASS\n", fails);
    return fails != 0;
}
