

from __future__ import annotations

import argparse
from collections import Counter, defaultdict
from pathlib import Path
import re
from urllib.error import URLError
from urllib.request import urlretrieve


# ENABLE1 is the public-domain game-word list used by WordHandy's solver.
ENABLE1_URL = "https://raw.githubusercontent.com/dolph/dictionary/master/enable1.txt"

def normalise_letters(value: str) -> str:
    """Keep letters only, so input such as 'a, e, t' also works."""
    return "".join(re.findall(r"[a-z]", value.lower()))


def can_make(word: str, available: Counter[str]) -> bool:
    """Return whether every letter in *word* is available often enough."""
    return not (Counter(word) - available)


def get_enable1_word_list(filename: Path) -> Path:
    """Download the ENABLE1 list once, only when it is not already saved."""
    if filename.is_file():
        return filename

    print("Downloading the ENABLE1 game-word list for first-time setup...")
    try:
        urlretrieve(ENABLE1_URL, filename)
    except (OSError, URLError) as error:
        raise SystemExit(
            "Could not download the ENABLE1 word list. Check your internet "
            f"connection, then run the program again.\nDetails: {error}"
        ) from error
    return filename


def load_words(filename: Path, minimum_length: int) -> set[str]:
    """Load alphabetic entries from the local ENABLE1 game-word list."""
    try:
        lines = filename.read_text(encoding="utf-8").splitlines()
    except OSError as error:
        raise SystemExit(f"Could not read word list {filename}: {error}") from error

    return {
        word
        for line in lines
        if (word := line.strip().lower()).isalpha() and len(word) >= minimum_length
    }


def find_words(
    letters: str,
    dictionary: set[str],
    minimum_length: int,
    short_word_threshold: int,
) -> dict[int, list[str]]:
    """Return matches grouped by length, limiting short words when appropriate."""
    available = Counter(letters)
    matches: defaultdict[int, list[str]] = defaultdict(list)

    for word in dictionary:
        # Game-style results are limited to 2-7 letters; do not display 8+ words.
        if minimum_length <= len(word) <= min(len(letters), 7) and can_make(word, available):
            matches[len(word)].append(word)

    for words in matches.values():
        words.sort()

    # Short words help when a letter set has few options. When there are many
    # ordinary 5-7 letter words, they make the answer list needlessly noisy.
    preferred_count = sum(
        len(words) for length, words in matches.items() if 5 <= length <= 7
    )
    if preferred_count >= short_word_threshold:
        matches.pop(2, None)
        matches.pop(3, None)

    # Shorter sections appear first; the longest words are at the bottom.
    return dict(sorted(matches.items()))


def print_results(letters: str, matches: dict[int, list[str]]) -> None:
    if not matches:
        print("No matching words found.")
        return

    total = sum(map(len, matches.values()))
    print(f"{total} word(s) can be made from: {letters}\n")
    for used, words in matches.items():
        unused = len(letters) - used
        description = f"uses {used} of {len(letters)} letters"
        if unused:
            description += f" ({unused} unused)"
        print(f"{description}:\n  {', '.join(words)}\n")


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Find dictionary words made from any subset of supplied letters."
    )
    parser.add_argument("letters", nargs="?", help="Letters to solve, e.g. triangle")
    parser.add_argument("--min-length", "-m", type=int, default=2,
                        help="Ignore words shorter than this (default: 2)")
    parser.add_argument(
        "--short-word-threshold", type=int, default=10,
        help="Hide 2-3 letter words when this many 5-7 letter words exist (default: 10)",
    )
    args = parser.parse_args()

    raw_letters = args.letters or input("Letters: ")
    letters = normalise_letters(raw_letters)
    if not letters:
        raise SystemExit("Please enter at least one letter.")
    if args.min_length < 1:
        raise SystemExit("--min-length must be at least 1.")
    if args.short_word_threshold < 1:
        raise SystemExit("--short-word-threshold must be at least 1.")

    enable1_file = Path(__file__).with_name("enable1.txt")
    dictionary = load_words(get_enable1_word_list(enable1_file), args.min_length)
    print_results(
        letters,
        find_words(letters, dictionary, args.min_length, args.short_word_threshold),
    )


if __name__ == "__main__":
    main()
