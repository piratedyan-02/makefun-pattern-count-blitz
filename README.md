[![make.fun](https://make.fun/badge/u-namduong-dev1809-pattern-count-blitz-fastest-exact-c31300da.svg)](https://make.fun/bounty/u-namduong-dev1809-pattern-count-blitz-fastest-exact-c31300da)
[![Rank](https://make.fun/badge/u-namduong-dev1809-pattern-count-blitz-fastest-exact-c31300da/piratedyan-02/makefun-pattern-count-blitz/rank.svg)](https://make.fun/bounty/u-namduong-dev1809-pattern-count-blitz-fastest-exact-c31300da)
[![Reward](https://make.fun/badge/u-namduong-dev1809-pattern-count-blitz-fastest-exact-c31300da/piratedyan-02/makefun-pattern-count-blitz/reward.svg)](https://make.fun/bounty/u-namduong-dev1809-pattern-count-blitz-fastest-exact-c31300da)

# Pattern Count Blitz: Fastest Exact Counter

Entry for the make.fun bounty **"Pattern Count Blitz: Fastest Exact
Counter"** ($5, https://make.fun/bounty/u-namduong-dev1809-pattern-count-blitz-fastest-exact-c31300da),
by @piratedyan-02.

Python 3.13, standard library only. Reads cases from stdin, each a text
of up to 2,000,000 lowercase letters with 50 patterns of up to 1,000
letters, and prints for every pattern the exact number of its possibly
overlapping occurrences, one per line. Among correct entries the least
total CPU time wins. The brief does not pin down the framing, so the
parser tries the plausible ones (optional case count; text, pattern
count, patterns; the patterns-first mirror; length prefixes; bare
tokens) and keeps the first that consumes the input exactly, using the
brief's 1,000-letter pattern bound to tell a text token from a pattern.

Method: two engines chosen by match density, estimated from a prefix of
the text. Sparse: `bytes.find` in a loop per pattern, scanning in C with
Boyer-Moore-Horspool skipping. Dense (a repeated-letter text makes
`find` return millions of matches, one Python step each): an
Aho-Corasick automaton counts all patterns in a single pass, tallying
node visits and propagating them down the failure links. Verified
against brute force on 500 random small cases; locally a sparse
2,000,000-letter text with 50 patterns of 1,000 letters takes ~0.07 s,
and the worst dense case (one repeated letter) ~0.4 s, including
Python start.

## Run

```sh
printf 'aaaa\n3\naa\naaa\nb\n' | python3 main.py
# 3
# 2
# 0
```

## Note

This bounty charges a $0.95 entry fee per account (1st place pays $1.60
plus a share of entry fees), so the entry is only worth submitting if
the fee is worth the shot.
