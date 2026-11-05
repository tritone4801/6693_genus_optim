"""Fixed deliberate qualification faults; never members of the legal catalog."""
from .common import ContractError


SOURCE_MUTATIONS = {
    "wrong_leaf_bit": ("src/rtl/aes_sbox.v", "assign sbox[8'h00] = 8'h63;", "assign sbox[8'h00] = 8'h62;"),
    "swapped_byte": ("src/rtl/aes_sbox.v", "new_sboxw[31 : 24] = sbox[sboxw[31 : 24]]", "new_sboxw[31 : 24] = sbox[sboxw[23 : 16]]"),
    "reset_change": ("src/rtl/aes.v", "result_reg <= 128'h0;", "result_reg <= 128'h1;"),
    "decrypt_only": ("src/rtl/aes.v", "assign core_encdec = encdec_reg;", "assign core_encdec = 1'b1;"),
    "aes256_only": ("src/rtl/aes.v", "assign core_keylen = keylen_reg;", "assign core_keylen = 1'b0;"),
    "extra_latency": ("src/rtl/aes.v", "result_reg <= core_result;", "result_reg <= result_reg;"),
}


def mutate_sources(contents, case):
    result = dict(contents)
    if case not in SOURCE_MUTATIONS:
        raise ContractError("Unknown fixed source fault")
    path, old, new = SOURCE_MUTATIONS[case]
    before, after = old.encode(), new.encode()
    if result[path].count(before) != 1:
        raise ContractError("Pinned qualification mutation no longer has one exact site: "+case)
    result[path] = result[path].replace(before, after, 1)
    return result
