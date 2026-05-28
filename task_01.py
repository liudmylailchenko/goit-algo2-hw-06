import hashlib
from typing import List, Dict


class BloomFilter:
    def __init__(self, size: int, num_hashes: int) -> None:
        if not isinstance(size, int) or size <= 0:
            raise ValueError("Filter size must be a positive integer.")
        if not isinstance(num_hashes, int) or num_hashes <= 0:
            raise ValueError("Number of hash functions must be a positive integer.")

        self.size = size
        self.num_hashes = num_hashes
        self.bit_array = bytearray(size)

    def _hashes(self, item: str):
        encoded = item.encode("utf-8")
        digest = hashlib.md5(encoded).digest()
        h1 = int.from_bytes(digest[:8], "big")
        h2 = int.from_bytes(digest[8:], "big")
        for i in range(self.num_hashes):
            yield (h1 + i * h2) % self.size

    def add(self, item: str) -> None:
        if not isinstance(item, str) or item == "":
            return
        for index in self._hashes(item):
            self.bit_array[index] = 1

    def __contains__(self, item: str) -> bool:
        return self.contains(item)

    def contains(self, item: str) -> bool:
        if not isinstance(item, str) or item == "":
            return False
        for index in self._hashes(item):
            if not self.bit_array[index]:
                return False
        return True


def check_password_uniqueness(
    bloom: BloomFilter, passwords: List[str]
) -> Dict[str, str]:
    results: Dict[str, str] = {}

    if not isinstance(bloom, BloomFilter):
        raise TypeError("First argument must be an instance of BloomFilter.")

    if passwords is None:
        return results

    for password in passwords:
        if not isinstance(password, str) or password == "":
            results[str(password)] = "invalid value"
            continue

        if password in bloom:
            results[password] = "already used"
        else:
            results[password] = "unique"
            bloom.add(password)

    return results


if __name__ == "__main__":
    bloom = BloomFilter(size=1000, num_hashes=3)

    existing_passwords = ["password123", "admin123", "qwerty123"]
    for password in existing_passwords:
        bloom.add(password)

    new_passwords_to_check = ["password123", "newpassword", "admin123", "guest"]
    results = check_password_uniqueness(bloom, new_passwords_to_check)

    for password, status in results.items():
        print(f"Password '{password}' - {status}.")
