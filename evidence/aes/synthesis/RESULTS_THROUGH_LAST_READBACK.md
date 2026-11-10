# Interim two-arm readback before VPN restoration

This snapshot records the observation available during the VPN interruption. The restored session collected the original terminal results for the full study. [Final report](REPORT.md) · [Current status](IMPLEMENTATION_STATUS.json)

The local accepted ledgers and policy replay cover two sealed arms. Each fresh baseline measured 2207.92230 source-Liberty area with 16.9 ps setup WNS.

| Method | Terminal state | Eligible / attempted | Best source-Liberty area | Reduction | First strict >3% | 5-hour mean verified reduction |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| JOINT_GUIDED | No complete path remained at the original horizon | 22 / 23 | 2053.08270 | 7.0129098293% | 2366.531 s | 4.3087698372% |
| P_ONLY | Exhausted all 12 recipes in 9092.7 s | 12 / 12 | 2207.71818 | 0.0092448905% | Censored at 18,000 s | 0.0053568665% |

The new guided winner is trial 0016. The chosen forward and inverse implementations are `explorer_normal` and `nist_low_depth` with HHE. Its 0.1 ps setup WNS and both complete proofs are bound in [WINNER.json](locked_guided_winner/WINNER.json). One guided trial was rejected for a Conformal solver abort. The local reproduction matched all 35 decisions, including 11 model-assisted guided decisions. [REPRODUCED_SUMMARY.json](two_arm_readback/REPRODUCED_SUMMARY.json)

The last successful SSH observation at 06:41 UTC on November 9 saw JOINT_RANDOM running its own fresh baseline on cadpc12. The final comparison, RTL_ONLY status and the new locked 2×2 still require native readback. Cisco Secure Client confirmed a disconnected Columbia VPN after the SSH timeout. [NETWORK_READBACK.json](NETWORK_READBACK.json)

Physical qualification independently sealed `BLOCKED_TECHNOLOGY_CONTRACT` when Innovus reproduced M10 `IMPTR-2101` during `route_special`. The matched physical gate remains blocked. [PHYSICAL_DIAGNOSIS.md](PHYSICAL_DIAGNOSIS.md)
