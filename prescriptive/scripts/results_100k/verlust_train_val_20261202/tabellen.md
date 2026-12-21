### Modus tf

| Menge | Ep. | Event-CE | Treffer | Fallzeit-MAE d | Abstand-MAE d | Abstand-MSE | Abstand-Logvar |
|---|---|---|---|---|---|---|---|
| Test | 3 | 0.390 | 0.865 | 0.790 | 0.525 | 2.311 | -6.722 |
| Test | 6 | 0.341 | 0.881 | 0.746 | 0.515 | 2.276 | -7.416 |
| Test | 9 | 0.331 | 0.882 | 0.727 | 0.512 | 2.275 | -7.846 |
| Test | 12 | 0.328 | 0.883 | 0.721 | 0.511 | 2.258 | -7.910 |
| Test | 15 | 0.328 | 0.883 | 0.713 | 0.513 | 2.249 | -8.122 |
| Training | 3 | 0.394 | 0.866 | 0.815 | 0.533 | 2.347 | -6.688 |
| Training | 6 | 0.347 | 0.881 | 0.766 | 0.526 | 2.308 | -7.376 |
| Training | 9 | 0.336 | 0.883 | 0.744 | 0.522 | 2.307 | -7.806 |
| Training | 12 | 0.332 | 0.883 | 0.735 | 0.521 | 2.289 | -7.873 |
| Training | 15 | 0.331 | 0.883 | 0.723 | 0.523 | 2.280 | -8.084 |
| Validierung | 3 | 0.395 | 0.863 | 0.805 | 0.585 | 2.696 | -6.659 |
| Validierung | 6 | 0.348 | 0.878 | 0.765 | 0.578 | 2.655 | -7.351 |
| Validierung | 9 | 0.336 | 0.880 | 0.746 | 0.574 | 2.656 | -7.779 |
| Validierung | 12 | 0.332 | 0.881 | 0.738 | 0.573 | 2.637 | -7.849 |
| Validierung | 15 | 0.331 | 0.882 | 0.729 | 0.574 | 2.625 | -8.062 |

Gepaarte Änderung Ep. 3 → 15 (gleiche Fälle, ± SE):

- Training: Event|CE -0.064 ± 0.003; Event|Treffer +0.017 ± 0.001; Fallzeit|MAE Tage -0.092 ± 0.013; Abstand|MAE Tage -0.010 ± 0.002; Abstand|MSE -0.067 ± 0.009; Abstand|Logvar -1.396 ± 0.013
- Validierung: Event|CE -0.065 ± 0.003; Event|Treffer +0.018 ± 0.001; Fallzeit|MAE Tage -0.076 ± 0.009; Abstand|MAE Tage -0.011 ± 0.002; Abstand|MSE -0.070 ± 0.009; Abstand|Logvar -1.404 ± 0.013
- Test: Event|CE -0.062 ± 0.003; Event|Treffer +0.018 ± 0.001; Fallzeit|MAE Tage -0.078 ± 0.010; Abstand|MAE Tage -0.012 ± 0.002; Abstand|MSE -0.062 ± 0.008; Abstand|Logvar -1.400 ± 0.013

### Modus frei

| Menge | Ep. | Event-CE | Treffer | Fallzeit-MAE d | Abstand-MAE d | Abstand-MSE | Abstand-Logvar |
|---|---|---|---|---|---|---|---|
| Test | 3 | 4.179 | 0.498 | 2.440 | 0.736 | 2.690 | -5.996 |
| Test | 6 | 4.654 | 0.515 | 2.422 | 0.728 | 2.647 | -6.739 |
| Test | 9 | 4.890 | 0.516 | 2.488 | 0.745 | 2.657 | -7.095 |
| Test | 12 | 5.067 | 0.515 | 2.578 | 0.750 | 2.658 | -7.230 |
| Test | 15 | 5.015 | 0.521 | 2.533 | 0.750 | 2.648 | -7.428 |
| Training | 3 | 4.168 | 0.501 | 2.441 | 0.741 | 2.741 | -6.012 |
| Training | 6 | 4.587 | 0.525 | 2.393 | 0.720 | 2.655 | -6.751 |
| Training | 9 | 4.816 | 0.526 | 2.469 | 0.742 | 2.681 | -7.094 |
| Training | 12 | 4.965 | 0.526 | 2.530 | 0.746 | 2.685 | -7.244 |
| Training | 15 | 5.007 | 0.527 | 2.485 | 0.744 | 2.675 | -7.445 |
| Validierung | 3 | 4.164 | 0.498 | 2.590 | 0.797 | 3.114 | -6.002 |
| Validierung | 6 | 4.616 | 0.519 | 2.560 | 0.781 | 3.056 | -6.735 |
| Validierung | 9 | 4.863 | 0.520 | 2.601 | 0.795 | 3.053 | -7.069 |
| Validierung | 12 | 4.975 | 0.524 | 2.657 | 0.793 | 3.055 | -7.223 |
| Validierung | 15 | 5.007 | 0.524 | 2.625 | 0.798 | 3.053 | -7.425 |

Gepaarte Änderung Ep. 3 → 15 (gleiche Fälle, ± SE):

- Training: Event|CE +0.839 ± 0.050; Event|Treffer +0.026 ± 0.005; Fallzeit|MAE Tage +0.044 ± 0.029; Abstand|MAE Tage +0.003 ± 0.005; Abstand|MSE -0.066 ± 0.022; Abstand|Logvar -1.433 ± 0.018
- Validierung: Event|CE +0.842 ± 0.048; Event|Treffer +0.026 ± 0.004; Fallzeit|MAE Tage +0.035 ± 0.029; Abstand|MAE Tage +0.001 ± 0.006; Abstand|MSE -0.060 ± 0.022; Abstand|Logvar -1.423 ± 0.018
- Test: Event|CE +0.836 ± 0.047; Event|Treffer +0.023 ± 0.004; Fallzeit|MAE Tage +0.093 ± 0.027; Abstand|MAE Tage +0.013 ± 0.005; Abstand|MSE -0.042 ± 0.019; Abstand|Logvar -1.432 ± 0.018
