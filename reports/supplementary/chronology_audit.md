# Chronology audit

Subjects processed: 3696. Multi-segment subjects: 3575. Cases failing a time check: 0 (in 0 subjects).

Checks per case: finite and strictly increasing start times, no overlap between 10 s segments, window sequence numbers in the same order. Only the case list actually visited per subject (longest first, until one was eligible) was checked.

Times are seconds from the start of the source record (125 Hz spacing within segments). No external check against the original VitalDB or MIMIC-III clocks was made.

| source | reason | count |
| --- | --- | --- |
| MIMIC | implausible_bp | 14409 |
| Vital | implausible_bp | 972 |
| Vital | ppg_features_unavailable | 1263 |
