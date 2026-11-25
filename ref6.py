"""Reference PC for the Erg Trail: all stats 6, Brawling 1 pt (CO/E -> 6)."""
import gurps_sim3 as S
from gurps_sim3 import T3
def pc6():
    # ST CO PR IN AR CH HT 6; HP FP Will Vision Move 6; Speed (6+6)/4 = 3.00, Dodge 6
    # Brawling-6 (CO+0); punch thr-1 = 1d-5 cr; Brawling parry 3 + 6/2 = 6
    return T3('PC6', 6, 6, 6, 6, 6, 6, 6, 6, 3.0, 6, 6, 1, -5, 'cr',
              parry=6, dodge=6, DR=0, stealth=1, CO=6, PR=6, IN=6, AR=6, CH=6,
              natural=True)
