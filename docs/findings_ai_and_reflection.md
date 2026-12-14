# Findings, AI use and reflection

## Findings

Electricity use grew steadily: data centres in mainland France used 4,339 GWh in 2024, 31% more than in 2018, mostly driven by the largest sites (above 50 GWh a year).

Emissions tracked the grid, not the electricity. They peaked at 211,000 t CO2e in 2022, when several nuclear reactors were down for repairs, and fell to 94,000 t CO2e in 2024, the lowest of the period, even though electricity use was the highest.

The grid factor matters more than the electricity data. Arcep, the French telecoms regulator, reports 178,000 t CO2e for 2024 while covering fewer sites, because its implied factor is about three times RTE's.

By 2030, with RTE's demand scenarios of 10 to 15 TWh, emissions could reach 217,000 to 546,000 t CO2e, 2 to 6 times the 2024 level. Even with a grid as clean as in 2024, they would at least double.

For city inventories (GPC I.2.2), data centres are a fast-growing source whose result depends mainly on the grid factor, so both should always be reported together.

## AI use

The tools were Python 3.12 on my own machine, with pandas, openpyxl and matplotlib; GitHub for the repository; and a chat-based AI assistant.

I defined the work from the scope of the case study. The steps were to set the question, find and assess the sources, build the calculation, add quality control, design the charts and write the documentation.

**AI assistance**

The assistant was most useful at the edges of the work:

- It checked licences and publication dates, which saved time on sources I did not know well.
- It produced a first draft of the script that I then reviewed, adjusted and simplified.
- It helped me confirm that the source CSVs loaded cleanly.
- It ran QA/QC passes on the code with test data to check that errors, flags and totals behaved as expected.
- It cleaned up wording and coherence in the documentation.

**What I decided and verified**


- The scope: France, at country level.
- The choice of institutional sources for electricity and emission factors.
- RTE as the central grid factor, with Arcep for validation, and global sources such as Electricity Maps left out.
- The 21% plausibility threshold, set at three times the largest yearly change in electricity use.
- The simplification of the 2030 projection to two fixed grid factors.
- The design of the four charts for a non-technical audience.
- The organisation of the source CSVs and the folder and document structure of the repository.
- Running the script on my machine, reading the values off RTE's figures and comparing totals with SDES and Arcep publications.

Session transcripts are not included. This section summarises the decisions instead.

## Reflection

**What worked:** the official French sources are complete and well documented, which made it possible to build the estimate at activity level and to explain the gap with Arcep. Keeping the tools simple made the script easy to rerun and replicate.

**What did not work:** some values had to be copied by hand from RTE and Arcep PDF reports and from RTE figures. I could not use or validate against Electricity Maps because its API is paid and time was short.

**Scope trade-offs:** the analysis is national and annual, so it does not show regional differences (most of the consumption sits in Île-de-France). Only sites above 1 GWh a year are counted, and only Scope 2 emissions.

**What I would not publish yet:** the 2030 figures, because they combine a demand scenario with a fixed grid factor. The Arcep comparison, until the contradiction is resolved: Arcep reports higher emissions for 2024 while RTE reports its grid as cleanest that year, and Arcep may be using a different emission factor, which it does not publish. And any result before a second person has reviewed it.

**With more time** I would add unit tests for the calculation and the quality rules instead of the manual checks I used, access the sources through APIs rather than copying values by hand, ask Arcep which emission factor it uses, compare against Electricity Maps' direct factor at national level through its API, add a regional view and the market-based method, and use more detailed charts so a non-expert reader can follow the values and estimates more easily.
