# Near-duplicate

## Klaim benchmark (104 query, Jaccard token >= 0.6)

- pasangan mirip: 33; temporal disengaja: 8; perlu diperiksa: 25; lintas split: 12

  - B-005 (test) vs B-006 (dev): jaccard 0.82, verdict SUPPORTED/REFUTED LINTAS-SPLIT
  - B-004 (test) vs B-023 (dev): jaccard 0.76, verdict SUPPORTED/SUPPORTED LINTAS-SPLIT
  - B-020 (test) vs B-023 (dev): jaccard 0.72, verdict SUPPORTED/SUPPORTED LINTAS-SPLIT
  - B-036 (dev) vs B-038 (test): jaccard 0.72, verdict SUPPORTED/SUPPORTED LINTAS-SPLIT
  - T-013 (test) vs T-042 (dev): jaccard 0.69, verdict REFUTED/NOT_ENOUGH_EVIDENCE LINTAS-SPLIT
  - B-023 (dev) vs B-050 (test): jaccard 0.65, verdict SUPPORTED/REFUTED LINTAS-SPLIT
  - B-001 (test) vs B-002 (dev): jaccard 0.63, verdict SUPPORTED/REFUTED LINTAS-SPLIT
  - B-003 (test) vs T-031 (dev): jaccard 0.62, verdict NOT_ENOUGH_EVIDENCE/NOT_ENOUGH_EVIDENCE LINTAS-SPLIT
  - B-013 (test) vs B-023 (dev): jaccard 0.60, verdict SUPPORTED/SUPPORTED LINTAS-SPLIT
  - B-023 (dev) vs B-038 (test): jaccard 0.60, verdict SUPPORTED/SUPPORTED LINTAS-SPLIT
  - B-033 (test) vs B-039 (test): jaccard 0.76, verdict SUPPORTED/SUPPORTED 
  - B-042 (test) vs B-043 (test): jaccard 0.73, verdict REFUTED/REFUTED 
  - T-007 (test) vs T-025 (test): jaccard 0.72, verdict SUPPORTED/SUPPORTED 
  - B-016 (dev) vs B-046 (dev): jaccard 0.71, verdict SUPPORTED/REFUTED 
  - T-009 (test) vs T-014 (test): jaccard 0.71, verdict SUPPORTED/SUPPORTED 
  - T-009 (test) vs T-039 (test): jaccard 0.71, verdict SUPPORTED/REFUTED 
  - B-001 (test) vs B-021 (test): jaccard 0.67, verdict SUPPORTED/SUPPORTED 
  - B-045 (test) vs B-048 (test): jaccard 0.67, verdict REFUTED/REFUTED 
  - B-013 (test) vs B-020 (test): jaccard 0.65, verdict SUPPORTED/SUPPORTED 
  - B-053 (test) vs T-001 (test): jaccard 0.64, verdict NOT_ENOUGH_EVIDENCE/SUPPORTED 

## Dokumen korpus

- 556 dokumen dicek; pasangan berbagi >=30% halaman identik: 0
