# Repeatability: run berulang pada subset test

Setiap konfigurasi dijalankan beberapa kali dengan seed berbeda (sampling, bukan greedy). Simpangan baku = sampel (n-1).

| config | run | n_query | macroF1_mean | macroF1_sd | akurasi_mean | akurasi_sd | false_conf_mean | false_conf_sd | macroF1_per_run | false_conf_per_run |
|---|---|---|---|---|---|---|---|---|---|---|
| b0 | 3 | 30 | 0.126 | 0.000 | 0.233 | 0.000 | nan | nan | 0.126 / 0.126 / 0.126 | n/a / n/a / n/a |
| b1 | 3 | 30 | 0.316 | 0.015 | 0.378 | 0.019 | 0.500 | 0.056 | 0.307 / 0.309 / 0.333 | 0.556 / 0.500 / 0.444 |
| b2 | 3 | 30 | 0.519 | 0.036 | 0.533 | 0.033 | 0.521 | 0.021 | 0.554 / 0.521 / 0.482 | 0.500 / 0.522 / 0.542 |
| b3 | 3 | 30 | 0.505 | 0.029 | 0.489 | 0.019 | 0.594 | 0.010 | 0.473 / 0.513 / 0.528 | 0.600 / 0.583 / 0.600 |
| b4 | 3 | 30 | 0.771 | 0.021 | 0.756 | 0.019 | 0.277 | 0.007 | 0.783 / 0.746 / 0.783 | 0.273 / 0.286 / 0.273 |
| b6 | 3 | 30 | 0.897 | 0.020 | 0.889 | 0.019 | 0.119 | 0.025 | 0.913 / 0.875 / 0.904 | 0.130 / 0.136 / 0.091 |
