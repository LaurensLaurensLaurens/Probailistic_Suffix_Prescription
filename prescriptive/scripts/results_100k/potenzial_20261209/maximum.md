# Woher kommen die Abweichungen? Züge je 100 Fälle (Bank-Soll-Modell, 12 Seeds × 200 Fälle)

Abweichungen je Fall: Bank 0.626 · feste Regel 0.945 · senden + ohne FT 0.515 · ohne FT, Leads start, Sperre 0.550 · reine Conformance 0.523 · Rev 04 P80 0.530

| Zug | Bank | feste Regel | senden + ohne FT | ohne FT, Leads start, Sperre | reine Conformance | Rev 04 P80 |
|---|---|---|---|---|---|---|
| −O_Returned | 8.4 | 10.1 | 9.2 | 8.9 | 9.0 | 8.2 |
| −O_Sent (online only) | 5.8 | 0.8 | 0.9 | 0.6 | 1.5 | 1.2 |
| +O_Created (nach O_Create Offer) | 5.5 | 5.9 | 5.5 | 5.7 | 4.9 | 6.0 |
| −O_Sent (mail and online) | 5.3 | 0.9 | 0.9 | 0.9 | 1.5 | 1.2 |
| +O_Returned (nach A_Validating) | 4.9 | 5.3 | 5.3 | 4.9 | 5.5 | 4.7 |
| +O_Create Offer (nach A_Incomplete) | 4.6 | 5.5 | 4.5 | 5.0 | 4.2 | 5.0 |
| +O_Returned (nach A_Incomplete) | 3.1 | 4.4 | 4.1 | 4.0 | 3.2 | 3.3 |
| +O_Sent (online only) (nach O_Created) | 3.0 | 3.2 | 2.6 | 3.2 | 2.2 | 3.2 |
| +O_Cancelled (nach O_Created) | 2.9 | 1.2 | 1.5 | 1.8 | 2.0 | 1.7 |
| +O_Sent (mail and online) (nach O_Created) | 2.2 | 2.2 | 2.5 | 2.4 | 2.4 | 2.5 |
| +W_Validate application (nach O_Returned) | 2.1 | 2.7 | 2.0 | 2.3 | 2.3 | 2.7 |
| −W_Complete application | 1.6 | 31.7 | 0.0 | 0.0 | 0.2 | 0.3 |
| +O_Cancelled (nach O_Cancelled) | 1.3 | 0.3 | 0.2 | 0.5 | 0.6 | 0.3 |
| +W_Validate application (nach A_Validating) | 1.2 | 1.9 | 1.2 | 1.2 | 1.4 | 1.1 |
| −A_Cancelled | 0.8 | 0.6 | 0.7 | 0.7 | 0.7 | 0.8 |
| +O_Returned (nach O_Sent (mail and online)) | 0.7 | 0.4 | 0.6 | 0.6 | 0.3 | 0.5 |
| +W_Call incomplete files (nach A_Incomplete) | 0.6 | 1.2 | 0.9 | 0.7 | 0.9 | 0.7 |
| +O_Cancelled (nach O_Sent (mail and online)) | 0.6 | 1.0 | 0.6 | 0.9 | 0.7 | 0.5 |
| +A_Incomplete (nach W_Call incomplete files) | 0.5 | 0.5 | 0.8 | 0.8 | 0.7 | 0.5 |
| +W_Handle leads (nach W_Handle leads) | 0.5 | 0.0 | 0.5 | 2.1 | 1.0 | 0.8 |
| +O_Cancelled (nach A_Complete) | 0.4 | 0.2 | 0.0 | 0.2 | 0.1 | 0.1 |
| +O_Returned (nach O_Sent (online only)) | 0.4 | 0.5 | 0.5 | 0.5 | 0.3 | 0.5 |
| +W_Call incomplete files (nach A_Validating) | 0.4 | 0.5 | 0.7 | 0.7 | 0.5 | 0.5 |
| +A_Cancelled (nach O_Cancelled) | 0.3 | 0.2 | 0.3 | 0.3 | 0.4 | 0.5 |
| −A_Accepted | 0.2 | 0.2 | 0.1 | 0.0 | 0.0 | 0.0 |
| +O_Refused (nach A_Denied) | 0.2 | 0.2 | 0.2 | 0.1 | 0.1 | 0.1 |
| +W_Assess potential fraud (nach W_Assess potential fraud) | 0.2 | 0.2 | 0.3 | 0.2 | 0.1 | 0.0 |
| +W_Complete application (nach A_Accepted) | 0.2 | 2.8 | 0.2 | 0.4 | 0.2 | 0.2 |
| +O_Create Offer (nach O_Returned) | 0.2 | 0.0 | 0.1 | 0.1 | 0.2 | 0.2 |
| −W_Call after offers | 0.2 | 0.3 | 0.2 | 0.2 | 0.2 | 0.3 |
| übrige Züge | 4.2 | 9.4 | 4.4 | 5.2 | 4.9 | 5.5 |

