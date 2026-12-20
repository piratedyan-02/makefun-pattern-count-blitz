#!/usr/bin/env python3
"""Fastest exact overlapping pattern-occurrence counter.

Entry for the make.fun bounty "Pattern Count Blitz: Fastest Exact
Counter" ($5,
https://make.fun/bounty/u-namduong-dev1809-pattern-count-blitz-fastest-exact-c31300da),
by @piratedyan-02.

Input (stdin): cases, each a text of up to 2,000,000 lowercase letters
with 50 patterns of up to 1,000 letters. The brief does not pin down the
framing, so the parser tries the plausible ones and keeps the first that
consumes the input exactly: an optional case count, then per case the
text, a pattern count and the patterns (length prefixes allowed), the
patterns-first mirror of that, and finally bare tokens (text then
patterns, chunked by 51 when several cases run together).
Output (stdout): for every pattern, in order, the exact number of its
possibly overlapping occurrences in its case's text, one per line.

Method: two engines, chosen by match density. Sparse case: bytes.find in
a loop per pattern, which scans in C with Boyer-Moore-Horspool skipping
(50 long patterns over a 2,000,000-letter text take ~0.02 s locally).
Dense case (a text of one repeated letter makes find return millions of
matches, one Python step each): if the find loop passes a match cap it
abandons and an Aho-Corasick automaton counts every pattern in a single
pass over the text (~0.35 s for 2,000,000 letters regardless of how many
matches there are), tallying node visits and propagating them down the
failure links. One-letter patterns and duplicates never reach either
engine. Standard library only, deterministic, no network.
"""
import sys
from collections import deque

MATCH_CAP = 120_000


def count_with_find(text: bytes, patterns):
    """Overlapping counts via bytes.find, or None if matches are dense."""
    answers = []
    total_matches = 0
    find = text.find
    for pattern in patterns:
        count = 0
        pos = find(pattern)
        while pos != -1:
            count += 1
            total_matches += 1
            if total_matches > MATCH_CAP:
                return None
            pos = find(pattern, pos + 1)
        answers.append(count)
    return answers


def count_with_aho_corasick(text: bytes, patterns):
    """Overlapping counts for all patterns in one pass over the text."""
    next_state = [{}]
    fail = [0]
    terminal = [[]]
    for index, pattern in enumerate(patterns):
        state = 0
        for ch in pattern:
            nxt = next_state[state].get(ch)
            if nxt is None:
                nxt = len(next_state)
                next_state[state][ch] = nxt
                next_state.append({})
                fail.append(0)
                terminal.append([])
            state = nxt
        terminal[state].append(index)
    queue = deque()
    order = []
    for state in next_state[0].values():
        fail[state] = 0
        queue.append(state)
    while queue:
        state = queue.popleft()
        order.append(state)
        for ch, nxt in next_state[state].items():
            f = fail[state]
            while f and ch not in next_state[f]:
                f = fail[f]
            fail[nxt] = next_state[f].get(ch, 0)
            queue.append(nxt)
    visits = [0] * len(next_state)
    state = 0
    for ch in text:
        while state and ch not in next_state[state]:
            state = fail[state]
        state = next_state[state].get(ch, 0)
        visits[state] += 1
    for state in reversed(order):
        visits[fail[state]] += visits[state]
    answers = [0] * len(patterns)
    for state, indices in enumerate(terminal):
        for index in indices:
            answers[index] = visits[state]
    return answers


def _looks_dense(text: bytes, patterns) -> bool:
    """Estimate match density from a prefix, to pick the engine upfront."""
    sample = text[:100_000]
    matches = 0
    for pattern in patterns:
        pos = sample.find(pattern)
        while pos != -1:
            matches += 1
            if matches > 6_000:
                return True
            pos = sample.find(pattern, pos + 1)
    # Short patterns also make each find scan slow (many partial matches
    # in a small alphabet), so they switch to the automaton sooner.
    average_length = sum(len(p) for p in patterns) / len(patterns)
    limit = MATCH_CAP if average_length >= 50 else 40_000
    return matches * len(text) > limit * len(sample)


def count_case(text: bytes, patterns):
    answers = [0] * len(patterns)
    unique = {}
    for index, pattern in enumerate(patterns):
        if not pattern:
            answers[index] = len(text) + 1
        elif len(pattern) > len(text):
            answers[index] = 0
        elif len(pattern) == 1:
            answers[index] = text.count(pattern)
        else:
            unique.setdefault(pattern, []).append(index)
    if unique:
        todo = list(unique)
        counts = None
        if len(text) > 200_000 and _looks_dense(text, todo):
            counts = count_with_aho_corasick(text, todo)
        if counts is None:
            counts = count_with_find(text, todo)
        if counts is None:
            counts = count_with_aho_corasick(text, todo)
        for pattern, count in zip(todo, counts):
            for index in unique[pattern]:
                answers[index] = count
    return answers


def _is_string(token: bytes) -> bool:
    return token.isalpha() or token == b"-"


def _value(token: bytes) -> bytes:
    return b"" if token == b"-" else token.lower()


def _take_string(tokens, pos):
    """One string token at pos, skipping a length prefix if present."""
    if pos < len(tokens) and tokens[pos].isdigit():
        if pos + 1 < len(tokens) and _is_string(tokens[pos + 1]) \
                and int(tokens[pos]) == len(_value(tokens[pos + 1])):
            pos += 1
        else:
            return None, pos
    if pos < len(tokens) and _is_string(tokens[pos]):
        return _value(tokens[pos]), pos + 1
    return None, pos


def _pattern_options(tokens, pos):
    """Ways to read a pattern block: (patterns, new_pos) pairs.

    A leading digit is usually the pattern count, but it can also be the
    length prefix of the first of 50 patterns; both readings are offered
    and the caller keeps whichever lets the whole input parse exactly.
    """
    options = []
    counts = []
    if pos < len(tokens) and tokens[pos].isdigit():
        counts.append((int(tokens[pos]), pos + 1))
    counts.append((50, pos))
    for count, start in counts:
        if not 0 < count <= 10000:
            continue
        patterns = []
        here = start
        for _ in range(count):
            pattern, here = _take_string(tokens, here)
            if pattern is None:
                break
            patterns.append(pattern)
        if len(patterns) == count and all(len(p) <= 1000 for p in patterns):
            options.append((patterns, here))
    return options


def _parse_cases(tokens, pos, cases, patterns_first):
    if cases == 0:
        return [] if pos == len(tokens) else None
    if patterns_first:
        for patterns, here in _pattern_options(tokens, pos):
            text, here = _take_string(tokens, here)
            if text is None:
                continue
            rest = _parse_cases(tokens, here, cases - 1, patterns_first)
            if rest is not None:
                return [(text, patterns)] + rest
        return None
    text, pos = _take_string(tokens, pos)
    if text is None:
        return None
    for patterns, here in _pattern_options(tokens, pos):
        rest = _parse_cases(tokens, here, cases - 1, patterns_first)
        if rest is not None:
            return [(text, patterns)] + rest
    return None


def parse_input(data: bytes):
    tokens = data.split()
    if not tokens:
        return []
    if tokens[0].isdigit():
        cases = int(tokens[0])
        if 0 < cases <= 500:
            for patterns_first in (False, True):
                parsed = _parse_cases(tokens, 1, cases, patterns_first)
                if parsed is not None:
                    return parsed
    for patterns_first in (False, True):
        parsed = _parse_cases(tokens, 0, 1, patterns_first)
        if parsed is not None:
            return parsed
    if tokens[0].isdigit():
        # A leading pattern count, then the text, then the patterns.
        count = int(tokens[0])
        text, pos = _take_string(tokens, 1)
        if text is not None and 0 < count <= 10000:
            patterns = []
            for _ in range(count):
                pattern, pos = _take_string(tokens, pos)
                if pattern is None:
                    break
                patterns.append(pattern)
            if len(patterns) == count and pos == len(tokens):
                return [(text, patterns)]
    strings = [_value(token) for token in tokens if _is_string(token)]
    if len(strings) < 2:
        return [(strings[0], [])] if strings else []
    if len(strings) > 51 and len(strings) % 51 == 0:
        return [(strings[i], strings[i + 1:i + 51])
                for i in range(0, len(strings), 51)]
    longest = max(range(len(strings)), key=lambda i: len(strings[i]))
    if longest != 0 and len(strings[longest]) > 10 * max(
            len(s) for i, s in enumerate(strings) if i != longest):
        patterns = strings[:longest] + strings[longest + 1:]
        return [(strings[longest], patterns)]
    return [(strings[0], strings[1:])]


def main() -> None:
    data = sys.stdin.buffer.read()
    if not data:
        return
    out = []
    for text, patterns in parse_input(data):
        out.extend(str(count) for count in count_case(text, patterns))
    if out:
        sys.stdout.write("\n".join(out) + "\n")


if __name__ == "__main__":
    main()
