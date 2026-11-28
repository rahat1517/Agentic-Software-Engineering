LAYERS = 28
KV_HEADS = 4
HEAD_DIM = 128
BYTES_PER_NUMBER = 2

ANSWER_KEY_MIB = {
    8192: None,
    32768: None,
}


def bytes_per_token(layers=LAYERS, kv_heads=KV_HEADS, head_dim=HEAD_DIM, bytes_per_number=BYTES_PER_NUMBER):
    return 2 * layers * kv_heads * head_dim * bytes_per_number


def kv_cache_bytes(tokens):
    return bytes_per_token() * tokens


def to_mib(number_of_bytes):
    return number_of_bytes / (1024 * 1024)


def within_10_percent(mine, key):
    return abs(mine - key) <= 0.10 * key


def main():
    print("Qwen2.5-7B: layers =", LAYERS, ", kv_heads =", KV_HEADS, ", head_dim =", HEAD_DIM,
          ", bytes =", BYTES_PER_NUMBER, "(fp16)")
    print("Per token = 2 x", LAYERS, "x", KV_HEADS, "x", HEAD_DIM, "x", BYTES_PER_NUMBER, "=",
          bytes_per_token(), "bytes")
    print()
    for tokens in [8192, 32768]:
        total = kv_cache_bytes(tokens)
        mib = to_mib(total)
        print(tokens, "tokens:", total, "bytes =", round(mib, 1), "MiB =", round(mib / 1024, 3), "GiB")
        key = ANSWER_KEY_MIB[tokens]
        if key is None:
            print("   answer key: not filled in yet")
        else:
            difference = (mib - key) / key * 100
            result = "PASS" if within_10_percent(mib, key) else "FAIL"
            print("   answer key:", key, "MiB, difference:", round(difference, 1), "%,", result)


if __name__ == "__main__":
    main()
