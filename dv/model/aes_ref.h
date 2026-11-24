#ifndef AES_REF_H
#define AES_REF_H
#include <stdint.h>

/* One AES block. encrypt=1/0, key_bytes = 16 or 32, byte arrays in FIPS-197 order. */
void aes_ref_block(int encrypt, int key_bytes, const uint8_t *key, const uint8_t in[16], uint8_t out[16]);

/* DPI-C wrapper; vectors use the svBitVecVal layout (word 0 = bits [31:0]). */
void dpi_aes(int encdec, int keylen, const uint32_t *key, const uint32_t *block, uint32_t *result);

#endif
