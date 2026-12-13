"""Preliminary data transcribed from docs/06_testes.md and docs/decisoes.md (D-095).

These numbers are what the team recorded by hand from the per-frame logs during the
event (04-05/12/2026). They are a stand-in until the CSV logs in dados/logs/ are
re-analysed by a script; every figure built from this file is marked PRELIMINARY.
"""

# Entry speed into the 180-degree U at the end of the long straight (encoder, 0.3 s
# before the line was lost) and whether the search recovered the correct branch.
# Source: D-095 ("busca certa a 79, 80, 99, 83, 79 e 75 cm/s; errada a 89, 100, 96, 89,
# 105 e 105 cm/s"), all with the reactive controller (no position-indexed zone).
U_REATIVO = [
    (79, True), (80, True), (99, True), (83, True), (79, True), (75, True),
    (89, False), (100, False), (96, False), (89, False), (105, False), (105, False),
]

# After D-096 (slow zone 780-1060 cm, command 0.40) -- docs/06_testes.md rows 35, 37, 40, 41.
U_ZONA = [(76, True), (50, True), (72, True), (63, True)]

# Completed laps that stopped by themselves (lap time in s, from the log unless noted),
# in chronological order. Source: docs/06_testes.md, competition rows 12-41.
# (label, time_s, uses_position_zones)
VOLTAS = [
    ("04/12 20:58 base", 49.5, False),
    ("04/12 21:30 step 1", 44.8, False),
    ("04/12 21:35 step 2", 38.8, False),
    ("04/12 21:38 step 2b", 38.7, False),
    ("04/12 21:40 step 3", 35.0, False),
    ("05/12 safe (37.7)", 37.7, False),
    ("05/12 07:54", 36.6, False),
    ("05/12 08:26 anticip.", 39.2, False),
    ("05/12 09:40 zones", 32.8, True),
    ("05/12 11:54 zones", 38.3, True),
    ("05/12 12:12 zones", 37.3, True),
    ("05/12 12:20 zones", 34.6, True),
    ("05/12 12:49 zones+D099", 36.1, True),
    ("05/12 round 1, lap 1", 34.7, True),
    ("05/12 round 1, lap 2", 35.3, True),
]
