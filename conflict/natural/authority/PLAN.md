# Independent adjudicator: national authority files (pre-registered)

Written 2026-11-25, before any authority-file birth date was fetched. The only authority data seen so far is how many census persons have a GND / LoC / BnF / NTA / VIAF identifier on Wikidata (282 / 198 / 134 / 116 / 440 of 603).

**Why.** The real-conflict finding is "underconfident relative to Wikidata editors". Proposition 9 shows that editors' extra evidence, or editor errors independent of the shown documents, can only flatten the calibration curve. The remaining alternative is editors whose errors follow the cues shown to the model. A second adjudicator that is independent of Wikidata's editors and of the cited sources tests this directly.

**Adjudicators** (fixed in advance; no others will be added after seeing data):
- **GND** (German National Library). Wikidata P227, `https://lobid.org/gnd/<id>.json`, field `dateOfBirth`. The year is the first 4-digit group.
- **LoC** (Library of Congress Name Authority File). Wikidata P244, `https://id.loc.gov/authorities/names/<id>.json`. The birth year is parsed from the authorised heading only when it matches `, <yyyy>-` or `, b. <yyyy>`. Headings with `ca.`, `fl.`, `?` or a date range for the birth year are not parsed.

**Independence rule.** An adjudicator is excluded for a person when any statement for the person, accepted or deprecated, cites it. A citation counts when the `stated_in` labels contain "Integrated Authority File", "GND", "Deutsche Nationalbibliothek", "Library of Congress", "LCNAF" or "Virtual International Authority File", or the reference URLs point to d-nb.info, lobid.org, id.loc.gov, loc.gov or viaf.org. VIAF is excluded because it aggregates both files.

**Resolution.**
- Each person's authority verdict uses the non-excluded adjudicators that return a parsed year.
  - If every such year equals the accepted year, the verdict is *accepted*.
  - If every such year equals the deprecated year, the verdict is *deprecated*.
  - If the years point to both claims, the verdict is *split*. If no year matches either claim, it is *neither*.
- Only *accepted* and *deprecated* verdicts count as resolved.

**Primary test (H1, census of 603).**
- Among resolved persons, test whether the share of *accepted* verdicts exceeds 0.5. One-sided exact binomial.
- Report the agreement rate with a Wilson 95% CI. This rate estimates how often editors agree with an independent adjudicator.

**Secondary (H2, calibration against the independent adjudicator).**
- Score the existing Pilot 11/11b verbal forecasts on Pilot 11 persons that the authority files resolve, renormalised as in `pilot11/followup/renorm.py`. Models: Haiku, Sonnet, Opus.
- y = 1 for the authority-confirmed claim.
- Report the recalibration slope with a person-cluster bootstrap CI.
- Run the Proposition 9 parametric null test (slope ≤ 1) for each model.
- If fewer than 25 of the 40 persons resolve, this arm is underpowered. A follow-up elicitation on additional resolved Pilot 9 persons will then be pre-registered **separately**, before any of its responses are collected.

**Descriptive (H3, herding).**
- Cue: the leave-one-out editorial track record shown in Pilot 12, comparing the best named source on each side.
- Show a 2×2 table: does the authority side with the cue × do the editors side with the authority. This is reported without a test. Authority errors correlate with the cue whenever the cue is informative, so a test would be biased toward finding herding.

**Known limitations, stated in advance.**
- Authority files are themselves fallible, and some may copy from the same upstream sources as the deprecated or accepted statement.
- GND has imported some data from Wikipedia. Agreement is therefore an upper bound on independence, not a certificate of truth.
