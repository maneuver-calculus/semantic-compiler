# Procedure-to-maneuver evidence atlas

Enterprise ATT&CK 20.1 · 2026-12-14 · Frozen local snapshot.

Every active direct uses relationship from an active group, campaign, malware or tool to the named active technique was included at its exact Enterprise collection revision. Parent and child techniques have distinct rosters.

Catalog-only placements retain their original basis. Report-backed additions and challenges appear separately. One checked passage can support a narrower claim than the catalog procedure. ‘With report warrants’ counts distinct procedures with at least one retained source claim.

Each maneuver has a technique-local ID, required context, mechanism, result and boundary. Each membership represents one independently reviewed tag. Multiple tags imply no sequence. Unresolved procedures have no tags.

| Technique | Procedures reviewed | Placed | Multi-core | Memberships | Unplaced | With report warrants | Matched citation edges |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [T1614.001 System Language Discovery](#T1614.001) | 42 | 41 | 19 | 66 | 1 | 19 | 32 / 49 |

<a id="T1614.001"></a>
## T1614.001 · System Language Discovery

40 procedures have a catalog-derived placement. With independently assessed report passages, 41 have a placement. 22 of 49 citation edges have at least one retained warrant. There are 24 distinct passage warrants.

Citation dispositions · 6 attribution or scope challenged, 3 candidates unconfirmed, 4 identity open, 1 no topic match in parsed blocks, 22 passage supported, 11 unavailable, 2 unreadable.

<a id="LANG-READ"></a>
### Read a language-related setting

Core `LANG-READ` · 15 distinct procedures.

- **P · Required context** A system or application exposes a language-related setting to the observing component.
- **m · Abstract mechanism** Obtain the value represented by that setting.
- **Q · Resulting state** A language-related value is available to the component if the read succeeds.

Grouping boundary · An identifier, preference, supported setting or indirect representation can supply the value. A configured value alone establishes neither a user’s language nor physical location.

Unknowns · Whether the read succeeded on a particular host, Privileges and required access, Use or persistence of the value.

**Implementation variants and member procedures**

- Active console language representation · [IcedID](#relationship--1cce3898-db84-438a-9a7a-5cea536e00e2)
- Collection attributed to deployed implants · [Ke3chang](#relationship--1a15d017-485e-403b-bad8-da8da074ffed)
- Default interface-language value · [Maze](#relationship--21409e96-7a2f-4109-b23e-1b43005aaaa4)
- Default language within a multi-field retrieval · [RedLine Stealer](#relationship--7e3b8db0-f8bf-4f61-bfc8-b87b5e42a998)
- Host locale information · [XCSSET](#relationship--1878edcb-e458-494c-81a5-34d8a0390957)
- Host system language identification · [Neoichor](#relationship--746c2ff0-e5a1-494f-a9c9-bc45faceb5c5)
- Input-layout evidence across variants · [StrelaStealer](#relationship--bcf269ba-f79e-4bdf-bbcf-a8313dad7edd)
- Keyboard mapping as a language indicator · [Zeus Panda](#relationship--a5cbd480-0147-4e70-9551-03a2b5b8fdcb)
- Supported language settings · [PUBLOAD](#relationship--39aa1d6a-fbd7-40cf-90ea-4e83ba2c45cd)
- System installation-language value · [Ryuk](#relationship--4e1f3e6e-33b5-475d-b19b-d9a43227cf1c)
- System language codes · [Storm-0501](#relationship--c4902c5f-62a8-4eb7-b86a-fb701ce8fc5f)
- System language settings · [BlackByte](#relationship--433a58df-14b4-4fc1-ace7-7610369b7094)
- System language value · [BlackByte Ransomware](#relationship--eac4ee74-494e-41fb-930b-096c5a392e66)
- The advisory describes LockBit 2.0 determining language settings, checking a condition, and exiting on a match. · [LockBit 2.0](#relationship--b4e02911-e7de-4561-a20d-56ddfd7eab44)
- User and system interface-language settings · [REvil](#relationship--b6bce22a-7318-483d-a7dc-0edf32814ee5)

<a id="LANG-TEST"></a>
### Test a language-related condition

Core `LANG-TEST` · 27 distinct procedures.

- **P · Required context** A criterion and some accessible evidence of the local language configuration exist.
- **m · Abstract mechanism** Assess whether the evidence satisfies the stated criterion.
- **Q · Resulting state** The assessment yields a possible match or nonmatch if it completes.

Grouping boundary · The result is a predicate, including presence, absence or membership. An attempted test or a described capability establishes no actual result. A later decision requires its own warrant.

Unknowns · Actual predicate result, Reliability of the indicator, Whether an application or keyboard setting represents the wider system.

**Implementation variants and member procedures**

- Agreement with a criterion in two language indicators · [Spark](#relationship--392980d3-6cac-4740-824c-4911ab10f135)
- Alternative language-identifier or layout evidence · [DEATHRANSOM](#relationship--6b59ebb4-4993-4a88-96ed-a25d21382d29)
- Alternative representations of a configured language · [GlassWorm](#relationship--ab0a634d-8b55-4f66-b800-e4d48ebcd7cc)
- Application language configuration · [MirrorFace](#relationship--23d11b47-6a99-47ee-bdb5-c6d1dc558782)
- Attempted keyboard-type classification · [Misdat](#relationship--d90f6beb-0936-40ca-b38c-269094d4ed02), [S-Type](#relationship--602c1dc8-314c-4149-805a-a9a741aa074e)
- Comparison across the enumerated collection · [SynAck](#relationship--cfed60a3-c288-4c12-bfe2-2c0234a3cfa7)
- Configured language membership · [LockBit 2.0](#relationship--b4e02911-e7de-4561-a20d-56ddfd7eab44)
- Environmental language indication · [Cuckoo Stealer](#relationship--1285411e-83a3-456a-a211-56896dba2942)
- Installed input-language presence · [Cuba](#relationship--19f3cd7b-3a05-452f-8198-1efdf8207684)
- Installed language presence · [DropBook](#relationship--b0b2abea-e4a0-4e96-8e71-9ff49b4759f7), [SharpStage](#relationship--dbe09d1f-9826-448d-83e0-5712f575fe76)
- Joint language and time-zone indicators · [CanisterWorm](#relationship--faccdb82-54fb-4d6c-a2ec-7cbfc9e5cc13)
- Keyboard and operating-system language indicators · [Avaddon](#relationship--1d47e8c0-9f0d-41d1-a889-609025b42298)
- Keyboard configuration as a predicate · [MarkiRAT](#relationship--149fbbae-8c2e-4391-bb93-47375d4a68be)
- Keyboard-language and character-set evidence · [Clop](#relationship--7a64941e-c585-4ded-b0d7-2d7f3d71eaa8)
- Language-code eligibility criterion · [Storm-0501](#relationship--c4902c5f-62a8-4eb7-b86a-fb701ce8fc5f)
- Locale-presence criterion · [LODEINFO](#relationship--602eff7d-5d1c-4023-9fae-a4125df43461)
- Localized user-interface evidence · [Flagpro](#relationship--1a67b676-a119-4968-a0ce-9f6f48b481de)
- Negative criterion over keyboard and language settings · [Bazar](#relationship--682dad6a-277f-46ae-8416-cba070ff5738)
- Operating-system preference criterion · [Gootloader](#relationship--5c12d816-bb1e-4f3b-8247-7a1780d2db01)
- System configuration criterion · [Mini Shai-Hulud](#relationship--5c316caa-ecd9-4185-bd42-16b16343d405)
- System language identifier criterion · [Mispadu](#relationship--29639eea-ddaf-44ce-95d3-053ba8a9eeb9)
- The advisory says a configuration option controls whether LockBit 3.0 performs its language check and describes termination when the checked condition holds. · [LockBit 3.0](#relationship--cf534a00-489d-4980-b647-e4ff020b96d1)
- The analyzed BlackByte ransomware checks the system’s default language against a list and terminates on a match. · [BlackByte Ransomware](#relationship--eac4ee74-494e-41fb-930b-096c5a392e66)
- The report describes deriving a language indication from keyboard mapping and stopping under a language-related condition in a campaign associated with Zeus Panda. · [Zeus Panda](#relationship--a5cbd480-0147-4e70-9551-03a2b5b8fdcb)
- The report describes inferring the language in use from the keyboard layout and withholding StrelaStealer execution on an unmatched configuration. · [StrelaStealer](#relationship--bcf269ba-f79e-4bdf-bbcf-a8313dad7edd)

<a id="LANG-INVENTORY"></a>
### Inventory installed language-related settings

Core `LANG-INVENTORY` · 2 distinct procedures.

- **P · Required context** A collection of installed settings can be inspected.
- **m · Abstract mechanism** Enumerate members of that collection.
- **Q · Resulting state** A collection of entries becomes available for inspection if enumeration succeeds.

Grouping boundary · Explicit collection enumeration differs from a single read or a membership test. Checking an installed configuration need not enumerate all entries.

Unknowns · Completeness in any one run, Actual entries on a particular host, Disposition of the collected entries.

**Implementation variants and member procedures**

- Enumeration of installed keyboard layouts · [SynAck](#relationship--cfed60a3-c288-4c12-bfe2-2c0234a3cfa7)
- The analysts describe a later Strela Stealer revision inspecting all installed layouts and, under a stated condition, comparing the default locale. · [StrelaStealer](#relationship--bcf269ba-f79e-4bdf-bbcf-a8313dad7edd)

<a id="LANG-DECISION"></a>
### Condition a subsequent action on language evidence

Core `LANG-DECISION` · 20 distinct procedures.

- **P · Required context** A language-related condition and a subsequent action subject to that condition are present.
- **m · Abstract mechanism** Use the condition outcome to determine the disposition of that action.
- **Q · Resulting state** The action has a conditional disposition, such as being withheld or stopped.

Grouping boundary · The material change concerns the action. An assertion of purpose, a language match, or a missing effect alone leaves the decision mechanism open. Conditional claims need no observed execution.

Unknowns · Whether the condition held in a given execution, Whether the other branch ran, Sufficiency of any other prerequisites.

**Implementation variants and member procedures**

- Check treated as a prerequisite to execution · [Spark](#relationship--392980d3-6cac-4740-824c-4911ab10f135)
- Continuation depends on satisfying the criterion · [Mispadu](#relationship--29639eea-ddaf-44ce-95d3-053ba8a9eeb9)
- Designed nonexecution under a preference condition · [Operation Dream Job](#relationship--04791b5e-1795-4a1c-a10d-71f919fc420e)
- Either indicator can condition exit · [DEATHRANSOM](#relationship--6b59ebb4-4993-4a88-96ed-a25d21382d29)
- Exit tied to the language test · [LockBit 2.0](#relationship--b4e02911-e7de-4561-a20d-56ddfd7eab44)
- Identified language conditions termination · [Zeus Panda](#relationship--a5cbd480-0147-4e70-9551-03a2b5b8fdcb)
- Inferred regional association conditions execution · [StealBit](#relationship--be1a4757-08b1-4fdc-95b5-cb3cc57da2d3)
- Language condition stops actions · [Mini Shai-Hulud](#relationship--5c316caa-ecd9-4185-bd42-16b16343d405)
- Language match conditions process termination · [REvil](#relationship--b6bce22a-7318-483d-a7dc-0edf32814ee5)
- Language-list result conditions termination · [Maze](#relationship--21409e96-7a2f-4109-b23e-1b43005aaaa4)
- Matched configuration conditions eventual exit · [SynAck](#relationship--cfed60a3-c288-4c12-bfe2-2c0234a3cfa7)
- Observed query with a conditional stop rule · [Ryuk](#relationship--4e1f3e6e-33b5-475d-b19b-d9a43227cf1c)
- One component’s process conditioned by another · [Malteiro](#relationship--f70697d6-11d6-4f1d-81ab-65bbe0d4e80c)
- The Avaddon paper describes comparing language and keyboard settings, with a matching condition followed by exit. · [Avaddon](#relationship--1d47e8c0-9f0d-41d1-a889-609025b42298)
- The advisory says a configuration option controls whether LockBit 3.0 performs its language check and describes termination when the checked condition holds. · [LockBit 3.0](#relationship--cf534a00-489d-4980-b647-e4ff020b96d1)
- The analyzed BlackByte ransomware checks the system’s default language against a list and terminates on a match. · [BlackByte Ransomware](#relationship--eac4ee74-494e-41fb-930b-096c5a392e66)
- The article describes a first-stage GlassWorm loader checking local configuration and stopping early under a matching condition. · [GlassWorm](#relationship--ab0a634d-8b55-4f66-b800-e4d48ebcd7cc)
- The report describes a locale check and conditional stop in a feature introduced in LODEINFO version 0.6.2. · [LODEINFO](#relationship--602eff7d-5d1c-4023-9fae-a4125df43461)
- The report describes inferring the language in use from the keyboard layout and withholding StrelaStealer execution on an unmatched configuration. · [StrelaStealer](#relationship--bcf269ba-f79e-4bdf-bbcf-a8313dad7edd)
- The report describes the CanisterWorm payload checking time-zone and locale configuration and changing its path under the stated condition. · [CanisterWorm](#relationship--faccdb82-54fb-4d6c-a2ec-7cbfc9e5cc13)

<a id="LANG-ASSOCIATION"></a>
### Infer regional association from language evidence

Core `LANG-ASSOCIATION` · 2 distinct procedures.

- **P · Required context** An observer has a language-related indicator and a possible association between it and a region.
- **m · Abstract mechanism** Interpret the indicator as evidence for a regional association.
- **Q · Resulting state** A host may be assigned an inferred regional association.

Grouping boundary · The result is an inference about the host. It does not establish actual host location, the identity of a user, or a subsequent action.

Unknowns · Accuracy and independence of the association, Actual location, Reliability of the underlying indicator.

**Implementation variants and member procedures**

- Default language as a location proxy · [StealBit](#relationship--be1a4757-08b1-4fdc-95b5-cb3cc57da2d3)
- Language preference as a regional proxy · [GrimAgent](#relationship--ac01b568-6d51-415f-8dd4-0d148fa204fb)

### Procedures and evidence

<a id="relationship--1d47e8c0-9f0d-41d1-a889-609025b42298"></a>
#### Avaddon · S0640

`relationship--1d47e8c0-9f0d-41d1-a889-609025b42298` @ 2026-04-29T14:23:05.945Z · report passage.

Subject revision · `malware--58c5a3a1-928f-4094-9e98-a5a4e56dd5f3` @ 2025-04-25T14:43:26.180Z. Technique revision · `attack-pattern--c1b68a96-3c48-49ea-a6c0-9b27359f9c19` @ 2026-05-12T15:12:00.713Z.

- [LANG-TEST](#LANG-TEST) · **Keyboard and operating-system language indicators** (catalog and report). The procedure reports checks for specified keyboard and OS language configurations and attributes an exclusion purpose to them.
- [LANG-DECISION](#LANG-DECISION) · **The Avaddon paper describes comparing language and keyboard settings, with a matching condition followed by exit.** (report). The Avaddon paper describes comparing language and keyboard settings, with a matching condition followed by exit.

Catalog qualification · The action disposition is described as a purpose without a particular state transition.

Alternatives · A conditional action decision could implement the stated purpose.

**Arxiv Avaddon Feb 2021** · passage supported. Yuste, J. Pastrana, S. (2021, February 9). Avaddon ransomware: an in-depth analysis and decryption of infected systems. Retrieved August 19, 2021.

Citation `relationship--1d47e8c0-9f0d-41d1-a889-609025b42298@2026-04-29T14:23:05.945Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · Avaddon ransomware: an in-depth analysis and decryption of infected systems Javier Yustea,∗, Sergio Pastranab a Universidad Rey Juan Carlos, Madrid b Universidad Carlos III, Madrid.

33 parsed blocks · 3 topical · 3 selected for contextual review.
[Cited source](<https://arxiv.org/pdf/2102.04796.pdf>) · [Returned location](<https://arxiv.org/pdf/2102.04796>) · HTTP 200 · 2026-12-10T18:26:03.113159+00:00.
Edition SHA-256 · `1a818261262a7cbe9ff6b72739f458db223325b53b81eaa5aed78fe0315ca452`.

**Source reports** · The Avaddon paper describes comparing language and keyboard settings, with a matching condition followed by exit.
MC warrant · partial · [LANG-TEST](#LANG-TEST), [LANG-DECISION](#LANG-DECISION) · elements m, Q. Native PDF extraction interleaves text columns. The statement concerns the analyzed binary and a conditional outcome.
Passage · page 7, paragraph 1 · normalized characters [0, 460) · `b6ace2d84dc5316612b1808f` · parser atlas-pdf-native/1 · block SHA-256 `9e60d7fd908633bdb99161e2a0dcb2df60b9a9122e87deba1f2b040356ce34eb`.

<a id="relationship--682dad6a-277f-46ae-8416-cba070ff5738"></a>
#### Bazar · S0534

`relationship--682dad6a-277f-46ae-8416-cba070ff5738` @ 2026-04-29T14:23:06.067Z · catalog only.

Subject revision · `malware--99fdf3b4-96ef-4ab9-b191-fc683441cad0` @ 2023-12-04T19:42:13.073Z. Technique revision · `attack-pattern--c1b68a96-3c48-49ea-a6c0-9b27359f9c19` @ 2026-05-12T15:12:00.713Z.

- [LANG-TEST](#LANG-TEST) · **Negative criterion over keyboard and language settings** (catalog). The described capability checks that the machine’s keyboard and language settings do not satisfy a particular condition.

Catalog qualification · The procedure does not establish which subsequent behavior, if any, depends on that negative result.

**NCC Group Team9 June 2020** · unavailable. Pantazopoulos, N. (2020, June 2). In-depth analysis of the new Team9 malware family. Retrieved December 1, 2020.

Citation `relationship--682dad6a-277f-46ae-8416-cba070ff5738@2026-04-29T14:23:06.067Z/external_references/0` · 1 description marker(s).

Identity · redirect outside bibliography/publisher HTTPS scope. Observed title · —.

0 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://research.nccgroup.com/2020/06/02/in-depth-analysis-of-the-new-team9-malware-family/>) · [Returned location](<https://research.nccgroup.com/2020/06/02/in-depth-analysis-of-the-new-team9-malware-family/>) · HTTP 307 · 2026-12-10T18:24:51.100741+00:00.

<a id="relationship--433a58df-14b4-4fc1-ace7-7610369b7094"></a>
#### BlackByte · G1043

`relationship--433a58df-14b4-4fc1-ace7-7610369b7094` @ 2026-07-31T18:47:35.849Z · catalog only.

Subject revision · `intrusion-set--02b16bd6-ae88-417a-8a3f-02c5e166175a` @ 2026-07-31T18:47:34.923Z. Technique revision · `attack-pattern--c1b68a96-3c48-49ea-a6c0-9b27359f9c19` @ 2026-05-12T15:12:00.713Z.

- [LANG-READ](#LANG-READ) · **System language settings** (catalog). The entry says the actor identified the system language settings and gives a purpose concerning follow-on execution.

Catalog qualification · The text does not state what execution decision followed or under which condition.

Alternatives · The stated purpose may correspond to a separate action decision.

**Picus BlackByte 2022** · attribution or scope challenged. Huseyin Can Yuceel. (2022, February 21). TTPs used by BlackByte Ransomware Targeting Critical Infrastructure. Retrieved December 16, 2024.

Citation `relationship--433a58df-14b4-4fc1-ace7-7610369b7094@2026-07-31T18:47:35.849Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · TTPs used by BlackByte Ransomware Targeting Critical Infrastructure.

144 parsed blocks · 2 topical · 2 selected for contextual review.
[Cited source](<https://www.picussecurity.com/resource/ttps-used-by-blackbyte-ransomware-targeting-critical-infrastructure>) · [Returned location](<https://www.picussecurity.com/resource/ttps-used-by-blackbyte-ransomware-targeting-critical-infrastructure>) · HTTP 200 · 2026-12-10T18:26:03.146839+00:00.
Edition SHA-256 · `007e718c59f266f359ae9e359c2ba9af8e4dffd92ef509c3022b2c4afcece73e`.

**Scope challenge** · The primary passages attribute language checks to BlackByte ransomware. The procedure is attached to the BlackByte intrusion set. Those identities and levels of attribution should remain separate.

<a id="relationship--eac4ee74-494e-41fb-930b-096c5a392e66"></a>
#### BlackByte Ransomware · S1180

`relationship--eac4ee74-494e-41fb-930b-096c5a392e66` @ 2026-04-29T14:23:06.245Z · report passage.

Subject revision · `malware--9454bb5d-3bdb-40f9-a878-b5fb446ded3d` @ 2024-12-17T02:00:37.437Z. Technique revision · `attack-pattern--c1b68a96-3c48-49ea-a6c0-9b27359f9c19` @ 2026-05-12T15:12:00.713Z.

- [LANG-READ](#LANG-READ) · **System language value** (catalog and report). The software is described as identifying the language of the victim system, without a stated comparison or use.
- [LANG-TEST](#LANG-TEST) · **The analyzed BlackByte ransomware checks the system’s default language against a list and terminates on a match.** (report). The analyzed BlackByte ransomware checks the system’s default language against a list and terminates on a match.
- [LANG-DECISION](#LANG-DECISION) · **The analyzed BlackByte ransomware checks the system’s default language against a list and terminates on a match.** (report). The analyzed BlackByte ransomware checks the system’s default language against a list and terminates on a match.

**Trustwave BlackByte 2021** · passage supported. Rodel Mendrez &amp; Lloyd Macrohon. (2021, October 15). BlackByte Ransomware – Pt. 1 In-depth Analysis. Retrieved December 16, 2024.

Citation `relationship--eac4ee74-494e-41fb-930b-096c5a392e66@2026-04-29T14:23:06.245Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · BlackByte Ransomware – Pt. 1 In-depth Analysis \| Trustwave.

220 parsed blocks · 3 topical · 3 selected for contextual review.
[Cited source](<https://www.trustwave.com/en-us/resources/blogs/spiderlabs-blog/blackbyte-ransomware-pt-1-in-depth-analysis/>) · [Returned location](<https://www.levelblue.com/blogs/spiderlabs-blog/blackbyte-ransomware-pt-1-in-depth-analysis>) · HTTP 200 · 2026-12-10T18:25:09.403789+00:00.
Edition SHA-256 · `f1972e83ad1751ec6750bf6526e2118a092c4cfd09f1a658719bfd6efb815793`.

**Source reports** · The analyzed BlackByte ransomware checks the system’s default language against a list and terminates on a match.
MC warrant · supported · [LANG-READ](#LANG-READ), [LANG-TEST](#LANG-TEST), [LANG-DECISION](#LANG-DECISION) · elements m, Q. This is the reported behavior of the analyzed ransomware. The passage does not document a particular matched host.
Passage · /html[1]/body[1]/div[1]/main[1]/article[1]/div[1]/div[1]/div[1]/div[2]/div[1]/div[2]/span[1]/div[3]/div[2]/p[11] · normalized characters [0, 170) · `d644e86c9fa106f4def9e137` · parser atlas-html-blocks/1 · block SHA-256 `70634c53c05cb54a5e216f85908498981335965c8a1cd6ee2b0bf84cfbf4d076`.

<a id="relationship--faccdb82-54fb-4d6c-a2ec-7cbfc9e5cc13"></a>
#### CanisterWorm · S9042

`relationship--faccdb82-54fb-4d6c-a2ec-7cbfc9e5cc13` @ 2026-07-31T02:36:40.702Z · report passage.

Subject revision · `malware--5b30f717-1d7b-4e91-a97d-be361d00aa5e` @ 2026-07-31T02:39:34.113Z. Technique revision · `attack-pattern--c1b68a96-3c48-49ea-a6c0-9b27359f9c19` @ 2026-05-12T15:12:00.713Z.

- [LANG-TEST](#LANG-TEST) · **Joint language and time-zone indicators** (catalog and report). The entry describes checking two distinct system indicators to identify a locale match before a later deployment.
- [LANG-DECISION](#LANG-DECISION) · **The report describes the CanisterWorm payload checking time-zone and locale configuration and changing its path under the stated condition.** (report). The report describes the CanisterWorm payload checking time-zone and locale configuration and changing its path under the stated condition.

Catalog qualification · A locale match is not independently verified geography, and temporal ordering alone leaves the causal decision open.

Alternatives · The ordering might reflect a decision condition; the description does not explicitly give the outcome on nonmatch.

**Aikido CanisterWorm MAR 2026** · passage supported. Eriksen, C. (2026, March 22). CanisterWorm Gets Teeth: TeamPCP's Kubernetes Wiper Targets Iran. Retrieved July 27, 2026.

Citation `relationship--faccdb82-54fb-4d6c-a2ec-7cbfc9e5cc13@2026-07-31T02:36:40.702Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · CanisterWorm Gets Teeth: TeamPCP's Kubernetes Wiper Targets Iran.

94 parsed blocks · 2 topical · 2 selected for contextual review.
[Cited source](<https://www.aikido.dev/blog/teampcp-stage-payload-canisterworm-iran>) · [Returned location](<https://www.aikido.dev/blog/teampcp-stage-payload-canisterworm-iran>) · HTTP 200 · 2026-12-10T18:24:51.693196+00:00.
Edition SHA-256 · `2f5a387fdcbf0fc24d3c9b71fbbb9d6e4c08bc93d91a18c29f05fcdec5d57630`.

**Source reports** · The report describes the CanisterWorm payload checking time-zone and locale configuration and changing its path under the stated condition.
MC warrant · supported · [LANG-TEST](#LANG-TEST), [LANG-DECISION](#LANG-DECISION) · elements m, Q. The settings are indicators. No independent physical location or observed branch outcome is established.
Passage · /html[1]/body[1]/div[1]/main[1]/div[2]/section[1]/div[2]/div[1]/div[1]/div[1]/div[1]/div[1]/div[1]/div[3]/p[10] · normalized characters [0, 151) · `bb3b4d6271550c446678d4de` · parser atlas-html-blocks/1 · block SHA-256 `2529b74c20676a15853e385adaa5e3abb2f3b583fe7de304509afb00ba634e54`.

**Palo Alto TeamPCP MAR 2026** · candidates unconfirmed. Unit 42. (2026, March 31). Weaponizing the Protectors: TeamPCP’s Multi-Stage Supply Chain Attack on Security Infrastructure. Retrieved July 1, 2026.

Citation `relationship--faccdb82-54fb-4d6c-a2ec-7cbfc9e5cc13@2026-07-31T02:36:40.702Z/external_references/1` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · Weaponizing the Protectors: TeamPCP’s Multi-Stage Supply Chain Attack on Security Infrastructure.

263 parsed blocks · 1 topical · 1 selected for contextual review.
[Cited source](<https://unit42.paloaltonetworks.com/teampcp-supply-chain-attacks/>) · [Returned location](<https://unit42.paloaltonetworks.com/teampcp-supply-chain-attacks/>) · HTTP 200 · 2026-12-10T18:24:51.816739+00:00.
Edition SHA-256 · `b09aab8f89daac706159ff4b4eba5eff53dee4b25a5066d8b469c50a4a35dc5c`.

**Candidate review** · The vendor’s natural-language example describes an analyst interacting with a security product. It contains no claim that the CanisterWorm payload inspected a host language setting.

<a id="relationship--7a64941e-c585-4ded-b0d7-2d7f3d71eaa8"></a>
#### Clop · S0611

`relationship--7a64941e-c585-4ded-b0d7-2d7f3d71eaa8` @ 2026-04-29T14:23:06.093Z · catalog only.

Subject revision · `malware--cad3ba95-8c89-4146-ab10-08daa813f9de` @ 2025-04-25T14:44:41.142Z. Technique revision · `attack-pattern--c1b68a96-3c48-49ea-a6c0-9b27359f9c19` @ 2026-05-12T15:12:00.713Z.

- [LANG-TEST](#LANG-TEST) · **Keyboard-language and character-set evidence** (catalog). The entry describes checking keyboard language and separately mentions a character-set check. It gives installation avoidance as a purpose.

Catalog qualification · The contribution of the two signals and the actual installation decision are unspecified.

Alternatives · A decision to withhold installation may implement that purpose.

**Mcafee Clop Aug 2019** · unavailable. Mundo, A. (2019, August 1). Clop Ransomware. Retrieved May 10, 2021.

Citation `relationship--7a64941e-c585-4ded-b0d7-2d7f3d71eaa8@2026-04-29T14:23:06.093Z/external_references/0` · 1 description marker(s).

Identity · curl 92: curl: (92) HTTP/2 stream 1 was not closed cleanly: INTERNAL_ERROR (err 2). Observed title · —.

0 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://www.mcafee.com/blogs/other-blogs/mcafee-labs/clop-ransomware/>) · [Returned location](<https://www.mcafee.com/blogs/other-blogs/mcafee-labs/clop-ransomware/>) · HTTP unavailable · 2026-12-10T18:26:03.203527+00:00.

<a id="relationship--19f3cd7b-3a05-452f-8198-1efdf8207684"></a>
#### Cuba · S0625

`relationship--19f3cd7b-3a05-452f-8198-1efdf8207684` @ 2026-04-29T14:23:05.940Z · catalog only.

Subject revision · `malware--6cd07296-14aa-403d-9229-6343d03d4752` @ 2025-04-25T14:43:42.282Z. Technique revision · `attack-pattern--c1b68a96-3c48-49ea-a6c0-9b27359f9c19` @ 2026-05-12T15:12:00.713Z.

- [LANG-TEST](#LANG-TEST) · **Installed input-language presence** (catalog). The stated capability checks whether a particular language is installed, using input-configuration evidence.

Catalog qualification · The entry does not claim an inventory result or a follow-on action.

**McAfee Cuba April 2021** · unavailable. Roccio, T., et al. (2021, April). Technical Analysis of Cuba Ransomware. Retrieved June 18, 2021.

Citation `relationship--19f3cd7b-3a05-452f-8198-1efdf8207684@2026-04-29T14:23:05.940Z/external_references/0` · 1 description marker(s).

Identity · curl 92: curl: (92) HTTP/2 stream 1 was not closed cleanly: INTERNAL_ERROR (err 2). Observed title · —.

0 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://www.mcafee.com/enterprise/en-us/assets/reports/rp-cuba-ransomware.pdf>) · [Returned location](<https://www.mcafee.com/enterprise/en-us/assets/reports/rp-cuba-ransomware.pdf>) · HTTP unavailable · 2026-12-10T18:26:03.226816+00:00.

<a id="relationship--1285411e-83a3-456a-a211-56896dba2942"></a>
#### Cuckoo Stealer · S1153

`relationship--1285411e-83a3-456a-a211-56896dba2942` @ 2026-04-29T14:23:05.929Z · catalog only.

Subject revision · `malware--457a5e8d-d964-4130-bde3-c07bb41a093e` @ 2024-10-28T16:22:59.359Z. Technique revision · `attack-pattern--c1b68a96-3c48-49ea-a6c0-9b27359f9c19` @ 2026-05-12T15:12:00.713Z.

- [LANG-TEST](#LANG-TEST) · **Environmental language indication** (catalog). The stated capability checks a system language indicator for an exclusion purpose.

Catalog qualification · The procedure does not say how a check result changes the action.

Alternatives · The exclusion purpose may correspond to an additional action decision.

**Kandji Cuckoo April 2024** · unavailable. Kohler, A. and Lopez, C. (2024, April 30). Malware: Cuckoo Behaves Like Cross Between Infostealer and Spyware. Retrieved August 20, 2024.

Citation `relationship--1285411e-83a3-456a-a211-56896dba2942@2026-04-29T14:23:05.929Z/external_references/0` · 1 description marker(s).

Identity · redirect outside bibliography/publisher HTTPS scope. Observed title · —.

0 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://www.kandji.io/blog/malware-cuckoo-infostealer-spyware>) · [Returned location](<https://www.kandji.io/blog/malware-cuckoo-infostealer-spyware>) · HTTP 301 · 2026-12-10T18:25:14.963203+00:00.

<a id="relationship--6b59ebb4-4993-4a88-96ed-a25d21382d29"></a>
#### DEATHRANSOM · S0616

`relationship--6b59ebb4-4993-4a88-96ed-a25d21382d29` @ 2026-04-29T14:23:06.071Z · catalog only.

Subject revision · `malware--6de9cad1-eed2-4e27-b0b5-39fa29349ea0` @ 2025-04-25T14:43:42.648Z. Technique revision · `attack-pattern--c1b68a96-3c48-49ea-a6c0-9b27359f9c19` @ 2026-05-12T15:12:00.713Z.

- [LANG-TEST](#LANG-TEST) · **Alternative language-identifier or layout evidence** (catalog). Some versions reportedly compared language identifier and keyboard-layout evidence. The scope is limited to those versions.
- [LANG-DECISION](#LANG-DECISION) · **Either indicator can condition exit** (catalog). The description explicitly associates a matching indicator with exit in those versions.

**FireEye FiveHands April 2021** · identity open. McLellan, T.  and Moore, J. et al. (2021, April 29). UNC2447 SOMBRAT and FIVEHANDS Ransomware: A Sophisticated Financial Threat. Retrieved June 2, 2021.

Citation `relationship--6b59ebb4-4993-4a88-96ed-a25d21382d29@2026-04-29T14:23:06.071Z/external_references/0` · 1 description marker(s).

Identity · observed title differs from bibliography. Observed title · Mandiant Cybersecurity Consulting \| Google Cloud.

847 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://www.fireeye.com/blog/threat-research/2021/04/unc2447-sombrat-and-fivehands-ransomware-sophisticated-financial-threat.html>) · [Returned location](<https://cloud.google.com/security/mandiant>) · HTTP 200 · 2026-12-10T18:26:03.251159+00:00.
Edition SHA-256 · `71464f5c20ac9a518dadb2eb181b038a996b05a21606c83bf2c4ce48c5f59454`.

<a id="relationship--b0b2abea-e4a0-4e96-8e71-9ff49b4759f7"></a>
#### DropBook · S0547

`relationship--b0b2abea-e4a0-4e96-8e71-9ff49b4759f7` @ 2026-04-29T14:23:06.166Z · report passage.

Subject revision · `malware--3ae6097d-d700-46c6-8b21-42fc0bcb48fa` @ 2025-04-25T14:43:03.619Z. Technique revision · `attack-pattern--c1b68a96-3c48-49ea-a6c0-9b27359f9c19` @ 2026-05-12T15:12:00.713Z.

- [LANG-TEST](#LANG-TEST) · **Installed language presence** (catalog and report). The entry reports checking whether a particular language was present in machine settings.

**BleepingComputer Molerats Dec 2020** · passage supported. Ilascu, I. (2020, December 14). Hacking group’s new malware abuses Google and Facebook services. Retrieved December 28, 2020.

Citation `relationship--b0b2abea-e4a0-4e96-8e71-9ff49b4759f7@2026-04-29T14:23:06.166Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · Hacking group’s new malware abuses Google and Facebook services.

65 parsed blocks · 1 topical · 1 selected for contextual review.
[Cited source](<https://www.bleepingcomputer.com/news/security/hacking-group-s-new-malware-abuses-google-and-facebook-services/>) · [Returned location](<https://www.bleepingcomputer.com/news/security/hacking-group-s-new-malware-abuses-google-and-facebook-services/>) · HTTP 200 · 2026-12-10T18:25:55.041157+00:00.
Edition SHA-256 · `e3b8a23f7971268955487c834fe942a44c0f2d3c42e484c4c6260f87cb3054f7`.

**Source reports** · The publisher attributes an installed-language check to both backdoors, previously identified in the article as DropBook and SharpStage.
MC warrant · partial · [LANG-TEST](#LANG-TEST) · elements m. This passage summarizes another research team’s findings and uses collective attribution. No individual test result is given.
Passage · /html[1]/body[1]/div[1]/section[3]/div[1]/div[1]/div[1]/div[1]/article[1]/div[1]/div[2]/p[20] · normalized characters [0, 264) · `d51a1bfae7de20912387548f` · parser atlas-html-blocks/1 · block SHA-256 `d931516b5d61ff25c2b2fe7fdc2dd35ec2a36025c7dec80f4e40a01a3ec1ed6c`.

<a id="relationship--1a67b676-a119-4968-a0ce-9f6f48b481de"></a>
#### Flagpro · S0696

`relationship--1a67b676-a119-4968-a0ce-9f6f48b481de` @ 2026-04-29T14:23:05.941Z · catalog only.

Subject revision · `malware--592260fb-dd5c-4a30-8d99-106a0485be0d` @ 2025-04-25T19:04:04.232Z. Technique revision · `attack-pattern--c1b68a96-3c48-49ea-a6c0-9b27359f9c19` @ 2026-05-12T15:12:00.713Z.

- [LANG-TEST](#LANG-TEST) · **Localized user-interface evidence** (catalog). The procedure describes a capability to check for particular languages using localized interface evidence.

Catalog qualification · The evidence concerns interface presentation; a system-wide preference and later decision remain unestablished.

**NTT Security Flagpro new December 2021** · unreadable. Hada, H. (2021, December 28).  Flagpro The new malware used by BlackTech. Retrieved March 25, 2022.

Citation `relationship--1a67b676-a119-4968-a0ce-9f6f48b481de@2026-04-29T14:23:05.941Z/external_references/0` · 1 description marker(s).

Identity · no native text blocks. Observed title · NTT Security.

0 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://insight-jp.nttsecurity.com/post/102hf3q/flagpro-the-new-malware-used-by-blacktech>) · [Returned location](<https://insight-jp.nttsecurity.com/post/102hf3q/flagpro-the-new-malware-used-by-blacktech>) · HTTP 200 · 2026-12-10T18:26:03.366546+00:00.
Edition SHA-256 · `e56cf55983380a6066be11b2d0169fe64d9434b7b29ccb5f43b33aa9a6bd2f89`.

<a id="relationship--ab0a634d-8b55-4f66-b800-e4d48ebcd7cc"></a>
#### GlassWorm · S9010

`relationship--ab0a634d-8b55-4f66-b800-e4d48ebcd7cc` @ 2026-04-29T14:23:06.158Z · report passage.

Subject revision · `malware--809bc57b-4d4c-43de-b698-448334ed8185` @ 2026-04-24T02:39:02.116Z. Technique revision · `attack-pattern--c1b68a96-3c48-49ea-a6c0-9b27359f9c19` @ 2026-05-12T15:12:00.713Z.

- [LANG-TEST](#LANG-TEST) · **Alternative representations of a configured language** (catalog and report). The entry reports checking multiple representations of a language setting and gives prevention of execution as the purpose.
- [LANG-DECISION](#LANG-DECISION) · **The article describes a first-stage GlassWorm loader checking local configuration and stopping early under a matching condition.** (report). The article describes a first-stage GlassWorm loader checking local configuration and stopping early under a matching condition.

Catalog qualification · A resulting branch outcome is not independently described.

Alternatives · The stated purpose may be implemented as a conditional execution decision.

**Socket GlassWorm January 2026** · passage supported. Kirill Boychenko. (2026, January 31). GlassWorm Loader Hits Open VSX via Developer Account Compromise. Retrieved April 10, 2026.

Citation `relationship--ab0a634d-8b55-4f66-b800-e4d48ebcd7cc@2026-04-29T14:23:06.158Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · GlassWorm Loader Hits Open VSX via Developer Account Compromise \| Socket.

84 parsed blocks · 4 topical · 4 selected for contextual review.
[Cited source](<https://socket.dev/blog/glassworm-loader-hits-open-vsx-via-suspected-developer-account-compromise>) · [Returned location](<https://socket.dev/blog/glassworm-loader-hits-open-vsx-via-suspected-developer-account-compromise>) · HTTP 200 · 2026-12-10T18:24:54.781303+00:00.
Edition SHA-256 · `bf9fbe3303261050f395d2a9f53ce2e364044a8592a9f1d014901d13bde6147e`.

**Source reports** · The article describes a first-stage GlassWorm loader checking local configuration and stopping early under a matching condition.
MC warrant · supported · [LANG-TEST](#LANG-TEST), [LANG-DECISION](#LANG-DECISION) · elements m, Q. The report discusses this loader stage and combines language and time-zone indicators.
Passage · /html[1]/body[1]/div[5]/div[1]/article[1]/div[1]/div[2]/div[1]/div[1]/p[16] · normalized characters [0, 405) · `6f4712eb7cc5161e6622442c` · parser atlas-html-blocks/1 · block SHA-256 `3c592485f2faa41c0f2b041865a05442d1137537b3f046083398f36abc651c0c`.

<a id="relationship--5c12d816-bb1e-4f3b-8247-7a1780d2db01"></a>
#### Gootloader · S1138

`relationship--5c12d816-bb1e-4f3b-8247-7a1780d2db01` @ 2026-04-29T14:23:06.051Z · report passage.

Subject revision · `malware--396c18b9-26fb-4435-8589-fb856502e4c4` @ 2024-06-19T20:03:19.442Z. Technique revision · `attack-pattern--c1b68a96-3c48-49ea-a6c0-9b27359f9c19` @ 2026-05-12T15:12:00.713Z.

- [LANG-TEST](#LANG-TEST) · **Operating-system preference criterion** (catalog and report). The stated capability determines whether an operating system has specific language preferences.

**Sophos Gootloader** · passage supported. Szappanos, G. &amp; Brandt, A. (2021, March 1). “Gootloader” expands its payload delivery options. Retrieved September 30, 2022.

Citation `relationship--5c12d816-bb1e-4f3b-8247-7a1780d2db01@2026-04-29T14:23:06.051Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · “Gootloader” expands its payload delivery options \| SOPHOS.

94 parsed blocks · 3 topical · 3 selected for contextual review.
[Cited source](<https://news.sophos.com/en-us/2021/03/01/gootloader-expands-its-payload-delivery-options/>) · [Returned location](<https://www.sophos.com/en-us/blog/gootloader-expands-its-payload-delivery-options>) · HTTP 200 · 2026-12-10T18:25:21.791469+00:00.
Edition SHA-256 · `7a6cece2c3da10d42f936c35e8fed864090c8cfcb5c4cce0e43b8f69ee76d2ed`.

**Source reports** · The analysts say the delivery script appears to assess language or localization preferences.
MC warrant · partial · [LANG-TEST](#LANG-TEST) · elements m. The authors qualify their interpretation. The described component is part of delivery, and its inference does not establish actual OS settings.
Passage · /html[1]/body[1]/main[1]/div[1]/section[3]/div[1]/div[1]/div[1]/div[2]/div[1]/div[1]/div[1]/p[18] · normalized characters [111, 547) · `cce2dc1818925a3838c7734f` · parser atlas-html-blocks/1 · block SHA-256 `33bc59f608bcd1a00e736a4ebb63aa426e12ad8747cc700eab556c9b5a348300`.

<a id="relationship--ac01b568-6d51-415f-8dd4-0d148fa204fb"></a>
#### GrimAgent · S0632

`relationship--ac01b568-6d51-415f-8dd4-0d148fa204fb` @ 2026-04-29T14:23:06.159Z · catalog only.

Subject revision · `malware--c9b99d03-ff11-4a48-95f0-82660d582c25` @ 2024-09-19T14:32:39.426Z. Technique revision · `attack-pattern--c1b68a96-3c48-49ea-a6c0-9b27359f9c19` @ 2026-05-12T15:12:00.713Z.

- [LANG-ASSOCIATION](#LANG-ASSOCIATION) · **Language preference as a regional proxy** (catalog). The entry attributes regional identification of hosts to a language-preference indicator. The resulting association is inferential.

Catalog qualification · The report attribution does not independently verify any host’s actual location or system default language.

**Group IB GrimAgent July 2021** · identity open. Priego, A. (2021, July). THE BROTHERS GRIM: THE REVERSING TALE OF GRIMAGENT MALWARE USED BY RYUK. Retrieved September 19, 2024.

Citation `relationship--ac01b568-6d51-415f-8dd4-0d148fa204fb@2026-04-29T14:23:06.159Z/external_references/0` · 1 description marker(s).

Identity · observed title differs from bibliography. Observed title · The Brothers Grim \| Group-IB Blog.

280 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://www.group-ib.com/blog/grimagent/>) · [Returned location](<https://www.group-ib.com/blog/grimagent/>) · HTTP 200 · 2026-12-10T18:25:21.998050+00:00.
Edition SHA-256 · `4f7647ca940c80f7c2674c6605a30912fd4ef6c9685bb31d7dc7b8c1d47934a8`.

<a id="relationship--1cce3898-db84-438a-9a7a-5cea536e00e2"></a>
#### IcedID · S0483

`relationship--1cce3898-db84-438a-9a7a-5cea536e00e2` @ 2026-04-29T14:23:05.944Z · catalog only.

Subject revision · `malware--5147ef15-1cae-4707-8ea1-bee8d98b7f1d` @ 2025-04-22T22:16:09.049Z. Technique revision · `attack-pattern--c1b68a96-3c48-49ea-a6c0-9b27359f9c19` @ 2026-05-12T15:12:00.713Z.

- [LANG-READ](#LANG-READ) · **Active console language representation** (catalog). The catalog reports a check of the active console’s country/language representation. The console is the scope of the observation.

**DFIR_Quantum_Ransomware** · no topic match in parsed blocks. DFIR. (2022, April 25). Quantum Ransomware. Retrieved July 26, 2024.

Citation `relationship--1cce3898-db84-438a-9a7a-5cea536e00e2@2026-04-29T14:23:05.944Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · Quantum Ransomware.

7 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://thedfirreport.com/2022/04/25/quantum-ransomware/>) · [Returned location](<https://thedfirreport.com/2022/04/25/quantum-ransomware/>) · HTTP 200 · 2026-12-10T18:25:24.433286+00:00.
Edition SHA-256 · `e7c124020f7f38a558aea66d1dc953d44f79c64bcc58acf34e131798590ea9cb`.

<a id="relationship--1a15d017-485e-403b-bad8-da8da074ffed"></a>
#### Ke3chang · G0004

`relationship--1a15d017-485e-403b-bad8-da8da074ffed` @ 2026-07-31T18:48:00.468Z · report passage.

Subject revision · `intrusion-set--6713ab67-e25b-49cc-808d-2b36d4fbc35c` @ 2026-07-31T18:47:59.619Z. Technique revision · `attack-pattern--c1b68a96-3c48-49ea-a6c0-9b27359f9c19` @ 2026-05-12T15:12:00.713Z.

- [LANG-READ](#LANG-READ) · **Collection attributed to deployed implants** (catalog and report). The group is reported to have used implants to collect a compromised system’s language identifier.

**Microsoft NICKEL December 2021** · passage supported. MSTIC. (2021, December 6). NICKEL targeting government organizations across Latin America and Europe. Retrieved March 18, 2022.

Citation `relationship--1a15d017-485e-403b-bad8-da8da074ffed@2026-07-31T18:48:00.468Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · NICKEL targeting government organizations across Latin America and Europe \| Microsoft Security Blog.

190 parsed blocks · 1 topical · 1 selected for contextual review.
[Cited source](<https://www.microsoft.com/security/blog/2021/12/06/nickel-targeting-government-organizations-across-latin-america-and-europe>) · [Returned location](<https://www.microsoft.com/en-us/security/blog/2021/12/06/nickel-targeting-government-organizations-across-latin-america-and-europe/>) · HTTP 200 · 2026-12-10T18:25:25.892061+00:00.
Edition SHA-256 · `8490a538941492e923bea9aa565fd734972ae85d17d088bc3aa43d4f1ef9ba41`.

**Source reports** · Microsoft lists a system language identifier among the information NICKEL implants are capable of collecting.
MC warrant · partial · [LANG-READ](#LANG-READ) · elements m. The list introduction supplies capability and collective attribution; the pinned catalog identifies NICKEL as a Ke3chang alias. This is not evidence of a completed collection.
Passage · /html[1]/body[1]/div[1]/main[1]/div[2]/div[2]/div[1]/ul[1]/li[3] · normalized characters [0, 18) · `c6a696291c5d5a389c1cec7b` · parser atlas-html-blocks/1 · block SHA-256 `e42e6fa7a64974cb22ce246bbb3dcafeb5d40598cd1f17bc12560d4f87a57b01`.

<a id="relationship--b4e02911-e7de-4561-a20d-56ddfd7eab44"></a>
#### LockBit 2.0 · S1199

`relationship--b4e02911-e7de-4561-a20d-56ddfd7eab44` @ 2026-04-29T14:23:06.172Z · report passage.

Subject revision · `malware--a4578560-42cf-4075-9fa2-056f0058c881` @ 2025-10-21T17:57:24.341Z. Technique revision · `attack-pattern--c1b68a96-3c48-49ea-a6c0-9b27359f9c19` @ 2026-05-12T15:12:00.713Z.

- [LANG-TEST](#LANG-TEST) · **Configured language membership** (catalog and report). The entry describes a capability to check for membership in a set of languages.
- [LANG-DECISION](#LANG-DECISION) · **Exit tied to the language test** (catalog and report). The same capability description associates a matching setting with exit. It does not establish an observed outcome.
- [LANG-READ](#LANG-READ) · **The advisory describes LockBit 2.0 determining language settings, checking a condition, and exiting on a match.** (report). The advisory describes LockBit 2.0 determining language settings, checking a condition, and exiting on a match.

**Palo Alto Lockbit 2.0 JUN 2022** · passage supported. Elsad, A. et al. (2022, June 9). LockBit 2.0: How This RaaS Operates and How to Protect Against It. Retrieved January 24, 2025.

Citation `relationship--b4e02911-e7de-4561-a20d-56ddfd7eab44@2026-04-29T14:23:06.172Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · LockBit 2.0: How This RaaS Operates and How to Protect Against It.

273 parsed blocks · 6 topical · 4 selected for contextual review.
[Cited source](<https://unit42.paloaltonetworks.com/lockbit-2-ransomware/>) · [Returned location](<https://unit42.paloaltonetworks.com/lockbit-2-ransomware/>) · HTTP 200 · 2026-12-10T18:25:32.254742+00:00.
Edition SHA-256 · `555b1966c9748f928f01f07f5fa53ce9baa4f0a3824abc702a75c2ee436475e2`.

**Source reports** · The publisher characterizes withholding LockBit 2.0 execution under a system-language condition as alleged.
MC warrant · partial · [LANG-DECISION](#LANG-DECISION) · elements Q. The passage explicitly qualifies its claim and distinguishes system language from keyboard layout.
Passage · /html[1]/body[1]/main[1]/section[2]/div[1]/div[1]/div[1]/div[1]/div[1]/ul[4]/li[2] · normalized characters [0, 211) · `918f4336c90d3b459ee5fea3` · parser atlas-html-blocks/1 · block SHA-256 `42f3c02b32532fa237a2f0d2fafce48686f33e8ba3fb5a35ae8671c0a5da1a64`.

**FBI Lockbit 2.0 FEB 2022** · passage supported. FBI. (2022, February 4). Indicators of Compromise Associated with LockBit 2.0 Ransomware. Retrieved January 24, 2025.

Citation `relationship--b4e02911-e7de-4561-a20d-56ddfd7eab44@2026-04-29T14:23:06.172Z/external_references/1` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · TLP:WHITE 4 February 2022 The following information is being provided by the FBI, with no guarantees or warranties, for potential use at the sole discretion of recipients to protec.

67 parsed blocks · 4 topical · 4 selected for contextual review.
[Cited source](<https://www.ic3.gov/CSA/2022/220204.pdf>) · [Returned location](<https://www.ic3.gov/CSA/2022/220204.pdf>) · HTTP 200 · 2026-12-10T18:25:32.562224+00:00.
Edition SHA-256 · `25aa51f6b0ca1697c013023058461138948aafb0b122fc9241df166a59d16839`.

**Source reports** · The advisory describes LockBit 2.0 determining language settings, checking a condition, and exiting on a match.
MC warrant · supported · [LANG-TEST](#LANG-TEST), [LANG-DECISION](#LANG-DECISION), [LANG-READ](#LANG-READ) · elements m, Q. The advisory describes behavior conditional on a setting, without confirming a particular host’s result.
Passage · page 2, paragraph 3 · normalized characters [278, 908) · `72d0f6376d33fe6084f62855` · parser atlas-pdf-native/1 · block SHA-256 `fe463d242dc34c8f737598dcfdcd20e8b17593d0130357af040b2c301c562cc9`.

<a id="relationship--cf534a00-489d-4980-b647-e4ff020b96d1"></a>
#### LockBit 3.0 · S1202

`relationship--cf534a00-489d-4980-b647-e4ff020b96d1` @ 2026-04-29T14:23:06.209Z · report passage.

Subject revision · `malware--71fe9df1-1c6f-430c-ab9b-ff3c11074e52` @ 2025-10-21T23:34:46.898Z. Technique revision · `attack-pattern--c1b68a96-3c48-49ea-a6c0-9b27359f9c19` @ 2026-05-12T15:12:00.713Z.

- [LANG-TEST](#LANG-TEST) · **The advisory says a configuration option controls whether LockBit 3.0 performs its language check and describes termination when the checked condition holds.** (report). The advisory says a configuration option controls whether LockBit 3.0 performs its language check and describes termination when the checked condition holds.
- [LANG-DECISION](#LANG-DECISION) · **The advisory says a configuration option controls whether LockBit 3.0 performs its language check and describes termination when the checked condition holds.** (report). The advisory says a configuration option controls whether LockBit 3.0 performs its language check and describes termination when the checked condition holds.

Catalog qualification · The entry says some language settings are associated with no effect. It does not identify a read, test, stopped action, or point at which the effect is prevented.

Alternatives · A conditional action decision would be one explanation for the language-dependent absence of effects.

**Joint Cybersecurity Advisory LockBit JUN 2023** · passage supported. CISA et al. (2023, June 14). UNDERSTANDING RANSOMWARE THREAT ACTORS: LOCKBIT. Retrieved February 5, 2025.

Citation `relationship--cf534a00-489d-4980-b647-e4ff020b96d1@2026-04-29T14:23:06.209Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · Co-Authored by: TLP:CLEAR Product ID: AA23-165A June 14, 2023 UNDERSTANDING RANSOMWARE THREAT ACTORS: LockBit Publication: June 14, 2023 Cybersecurity and Infrastructure Security A.

223 parsed blocks · 2 topical · 2 selected for contextual review.
[Cited source](<https://www.cisa.gov/sites/default/files/2023-06/aa23-165a_understanding_TA_LockBit_0.pdf>) · [Returned location](<https://www.cisa.gov/sites/default/files/2023-06/aa23-165a_understanding_TA_LockBit_0.pdf>) · HTTP 200 · 2026-12-10T18:26:03.390345+00:00.
Edition SHA-256 · `ee5f1bd8d8ab0bedac1b11b69dc482ec7073f280d4f0c644334c015a463cf29c`.

**Source reports** · The advisory associates specified language configurations with absence of infection by LockBit 3.0.
MC warrant · partial · no core warranted · elements Q. The absence of an infection is the observable outcome. The passage alone does not identify a check or an action that stopped.
Passage · page 18, paragraph 12 · normalized characters [0, 159) · `07a6003d830aaeb121e5043e` · parser atlas-pdf-native/1 · block SHA-256 `20e60614814c335181b6c28db8bb3119aa2e35a762ceb65fdfc3a63efdc0397a`.

**Joint Cybersecurity Advisory LockBit 3.0 MAR 2023** · passage supported. FBI et al. (2023, March 16). #StopRansomware: LockBit 3.0. Retrieved February 5, 2025.

Citation `relationship--cf534a00-489d-4980-b647-e4ff020b96d1@2026-04-29T14:23:06.209Z/external_references/1` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · TLP:CLEAR Coauthored by: Product ID: AA23-075A March 16, 2023 #StopRansomware: LockBit 3.0 SUMMARY Note: this joint Cybersecurity Advisory (CSA) is part of an Actions to take today.

162 parsed blocks · 3 topical · 3 selected for contextual review.
[Cited source](<https://www.cisa.gov/sites/default/files/2023-03/aa23-075a-stop-ransomware-lockbit.pdf>) · [Returned location](<https://www.cisa.gov/sites/default/files/2023-03/aa23-075a-stop-ransomware-lockbit.pdf>) · HTTP 200 · 2026-12-10T18:25:32.569166+00:00.
Edition SHA-256 · `a2e766cb8b52050e5ad264d09f84112d54b8c3e6086a9a0bc80bb380996114bb`.

**Source reports** · The advisory says a configuration option controls whether LockBit 3.0 performs its language check and describes termination when the checked condition holds.
MC warrant · supported · [LANG-TEST](#LANG-TEST), [LANG-DECISION](#LANG-DECISION) · elements P, m, Q. The option is one explicit prerequisite for this runtime check; the complete preconditions and any observed outcome remain unknown.
Passage · page 2, paragraph 4 · normalized characters [1374, 2004) · `6f2230662111eb6344dc9ee1` · parser atlas-pdf-native/1 · block SHA-256 `1b9982a73d55e3c3f731ced8e7f8d1c50ee7cacba6357660ac73c78fdee4367b`.

<a id="relationship--602eff7d-5d1c-4023-9fae-a4125df43461"></a>
#### LODEINFO · S9020

`relationship--602eff7d-5d1c-4023-9fae-a4125df43461` @ 2026-04-29T14:23:06.056Z · report passage.

Subject revision · `malware--7908f855-5b5b-4d6a-acbc-af6b45ec27ad` @ 2026-05-12T15:12:00.735Z. Technique revision · `attack-pattern--c1b68a96-3c48-49ea-a6c0-9b27359f9c19` @ 2026-05-12T15:12:00.713Z.

- [LANG-TEST](#LANG-TEST) · **Locale-presence criterion** (catalog and report). The attributed capability looks for a particular locale on a host. No result or follow-on action is stated.
- [LANG-DECISION](#LANG-DECISION) · **The report describes a locale check and conditional stop in a feature introduced in LODEINFO version 0.6.2.** (report). The report describes a locale check and conditional stop in a feature introduced in LODEINFO version 0.6.2.

**Kaspersky LODEINFO Part II OCT 2022** · passage supported. Ishimaru, S. (2022, October 31). APT10: Tracking down LODEINFO 2022, part II. Retrieved April 17, 2026.

Citation `relationship--602eff7d-5d1c-4023-9fae-a4125df43461@2026-04-29T14:23:06.056Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · APT10: Tracking down LODEINFO 2022, part II \| Securelist.

204 parsed blocks · 4 topical · 4 selected for contextual review.
[Cited source](<https://securelist.com/apt10-tracking-down-lodeinfo-2022-part-ii/107745/>) · [Returned location](<https://securelist.com/apt10-tracking-down-lodeinfo-2022-part-ii/107745/>) · HTTP 200 · 2026-12-10T18:24:56.671386+00:00.
Edition SHA-256 · `1703f475fda5e9a11f3efd43f885e29421b242c0d4ce3c5a9f6b0d3b625d7e67`.

**Source reports** · The report describes a locale check and conditional stop in a feature introduced in LODEINFO version 0.6.2.
MC warrant · supported · [LANG-TEST](#LANG-TEST), [LANG-DECISION](#LANG-DECISION) · elements m, Q. The described feature is version-scoped. The claim gives no location determination or observed stop on a particular host.
Passage · /html[1]/body[1]/main[1]/section[2]/div[1]/article[1]/div[1]/div[1]/div[2]/div[1]/div[1]/div[2]/div[1]/p[22] · normalized characters [0, 197) · `6c7ec737aaf24e05b8b2fd62` · parser atlas-html-blocks/1 · block SHA-256 `3188f7f2059eb6449639e1b64afc543ba27c74bf1299af0ee29ce5048cbd2723`.

<a id="relationship--f70697d6-11d6-4f1d-81ab-65bbe0d4e80c"></a>
#### Malteiro · G1026

`relationship--f70697d6-11d6-4f1d-81ab-65bbe0d4e80c` @ 2026-07-31T18:48:16.190Z · catalog only.

Subject revision · `intrusion-set--bf668120-e9a6-4017-a014-bfc0f5232656` @ 2026-07-31T18:48:14.986Z. Technique revision · `attack-pattern--c1b68a96-3c48-49ea-a6c0-9b27359f9c19` @ 2026-05-12T15:12:00.713Z.

- [LANG-DECISION](#LANG-DECISION) · **One component’s process conditioned by another** (catalog). The catalog attributes termination of Mispadu’s process to Malteiro when the machine language fails the stated criterion.

Catalog qualification · The row attributes the resulting action to Malteiro. It does not identify which component acquired the language value.

**SCILabs Malteiro 2021** · unavailable. SCILabs. (2021, December 23). Cyber Threat Profile Malteiro. Retrieved March 13, 2024.

Citation `relationship--f70697d6-11d6-4f1d-81ab-65bbe0d4e80c@2026-07-31T18:48:16.190Z/external_references/0` · 1 description marker(s).

Identity · redirect outside bibliography/publisher HTTPS scope. Observed title · —.

0 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://blog.scilabs.mx/en/cyber-threat-profile-malteiro/>) · [Returned location](<https://blog.scilabs.mx/en/2021/12/23/cyber-threat-profile-malteiro/>) · HTTP 302 · 2026-12-10T18:25:35.485666+00:00.

<a id="relationship--149fbbae-8c2e-4391-bb93-47375d4a68be"></a>
#### MarkiRAT · S0652

`relationship--149fbbae-8c2e-4391-bb93-47375d4a68be` @ 2026-04-29T14:23:05.932Z · catalog only.

Subject revision · `malware--532c6004-b1e8-415b-9516-f7c14ba783b1` @ 2025-04-25T14:43:19.128Z. Technique revision · `attack-pattern--c1b68a96-3c48-49ea-a6c0-9b27359f9c19` @ 2026-05-12T15:12:00.713Z.

- [LANG-TEST](#LANG-TEST) · **Keyboard configuration as a predicate** (catalog). The capability tests whether the keyboard has a particular language setting. The result would describe the keyboard.

**Kaspersky Ferocious Kitten Jun 2021** · unavailable. GReAT. (2021, June 16). Ferocious Kitten: 6 Years of Covert Surveillance in Iran. Retrieved September 22, 2021.

Citation `relationship--149fbbae-8c2e-4391-bb93-47375d4a68be@2026-04-29T14:23:05.932Z/external_references/0` · 1 description marker(s).

Identity · curl 56: curl: (56) Failure writing output to destination, passed 8192 returned 0. Observed title · —.

0 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://securelist.com/ferocious-kitten-6-years-of-covert-surveillance-in-iran/102806/>) · [Returned location](<https://securelist.com/ferocious-kitten-6-years-of-covert-surveillance-in-iran/102806/>) · HTTP unavailable · 2026-12-10T18:25:35.643934+00:00.

<a id="relationship--21409e96-7a2f-4109-b23e-1b43005aaaa4"></a>
#### Maze · S0449

`relationship--21409e96-7a2f-4109-b23e-1b43005aaaa4` @ 2026-04-29T14:23:05.950Z · catalog only.

Subject revision · `malware--d9f7383c-95ec-4080-bbce-121c9384457b` @ 2025-04-25T14:44:49.604Z. Technique revision · `attack-pattern--c1b68a96-3c48-49ea-a6c0-9b27359f9c19` @ 2026-05-12T15:12:00.713Z.

- [LANG-READ](#LANG-READ) · **Default interface-language value** (catalog). The description reports checking the machine’s language through the default interface-language setting.
- [LANG-DECISION](#LANG-DECISION) · **Language-list result conditions termination** (catalog). The procedure explicitly relates a matching value to termination of execution.

**McAfee Maze March 2020** · unavailable. Mundo, A. (2020, March 26). Ransomware Maze. Retrieved May 18, 2020.

Citation `relationship--21409e96-7a2f-4109-b23e-1b43005aaaa4@2026-04-29T14:23:05.950Z/external_references/0` · 1 description marker(s).

Identity · curl 92: curl: (92) HTTP/2 stream 1 was not closed cleanly: INTERNAL_ERROR (err 2). Observed title · —.

0 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://www.mcafee.com/blogs/other-blogs/mcafee-labs/ransomware-maze/>) · [Returned location](<https://www.mcafee.com/blogs/other-blogs/mcafee-labs/ransomware-maze/>) · HTTP unavailable · 2026-12-10T18:25:35.715632+00:00.

<a id="relationship--5c316caa-ecd9-4185-bd42-16b16343d405"></a>
#### Mini Shai-Hulud · S9043

`relationship--5c316caa-ecd9-4185-bd42-16b16343d405` @ 2026-07-29T20:41:28.009Z · report passage.

Subject revision · `malware--7f211b2e-c008-4cac-9ea8-29bd7edd50a4` @ 2026-07-31T02:40:12.281Z. Technique revision · `attack-pattern--c1b68a96-3c48-49ea-a6c0-9b27359f9c19` @ 2026-05-12T15:12:00.713Z.

- [LANG-TEST](#LANG-TEST) · **System configuration criterion** (catalog and report). The entry describes an ability to check the system’s language configuration.
- [LANG-DECISION](#LANG-DECISION) · **Language condition stops actions** (catalog and report). The description ties a particular configured language to termination of actions without identifying a particular execution.

**Wiz Mini Shai-Hulud MAY 2026** · passage supported. McCarthy, R., Cohen, A., and Read, B. (2026, May 12). Mini Shai-Hulud Strikes Again: TanStack + more npm Packages Compromised. Retrieved July 16, 2026.

Citation `relationship--5c316caa-ecd9-4185-bd42-16b16343d405@2026-07-29T20:41:28.009Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · Mini Shai-Hulud Strikes Again: TanStack + more npm Packages Compromised \| Wiz Blog.

284 parsed blocks · 3 topical · 3 selected for contextual review.
[Cited source](<https://www.wiz.io/blog/mini-shai-hulud-strikes-again-tanstack-more-npm-packages-compromised>) · [Returned location](<https://www.wiz.io/blog/mini-shai-hulud-strikes-again-tanstack-more-npm-packages-compromised>) · HTTP 200 · 2026-12-10T18:26:03.395065+00:00.
Edition SHA-256 · `45fed52bc809a5bd862adaca882752ff1816de0fe9c8e3e2872fc012f48b90b4`.

**Source reports** · The report attributes a language-configuration check and conditional termination to the Mini Shai-Hulud variant it analyzed.
MC warrant · supported · [LANG-TEST](#LANG-TEST), [LANG-DECISION](#LANG-DECISION) · elements m, Q. A conditional behavior in this variant does not establish a particular machine’s settings.
Passage · /html[1]/body[1]/div[2]/div[5]/div[1]/div[1]/article[1]/div[1]/p[14] · normalized characters [0, 162) · `f084989421b2e7877bf18f30` · parser atlas-html-blocks/1 · block SHA-256 `cf09e40e4ec07bd44240779250f854211c5fc1b88324e8742cf5fb394799f817`.

**Phoenix TeamPCP 20 MAY 2026** · attribution or scope challenged. Webb, M. (2026, May 20). TeamPCP Wave Four: GitHub Breach via Poisoned VS Code Extension, durabletask PyPI Worm, and ~4,000 Internal Repositories Exfiltrated. Retrieved July 16, 2026.

Citation `relationship--5c316caa-ecd9-4185-bd42-16b16343d405@2026-07-29T20:41:28.009Z/external_references/1` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · TeamPCP Breaches GitHub via VS Code Extension and durabletask Worm.

316 parsed blocks · 2 topical · 2 selected for contextual review.
[Cited source](<https://phoenix.security/teampcp-github-breach-durabletask-pypi-supply-chain-wave-four-2026/>) · [Returned location](<https://phoenix.security/teampcp-github-breach-durabletask-pypi-supply-chain-wave-four-2026/>) · HTTP 200 · 2026-12-10T18:24:57.304977+00:00.
Edition SHA-256 · `d8edc142b9ac21c413c8f7ecf35cfd95c2c72072a2a045d351433902d50e9f70`.

**Scope challenge** · The passage describes a payload in a separate named wave. It does not bind that payload’s configuration checks to the selected Mini Shai-Hulud procedure.

<a id="relationship--23d11b47-6a99-47ee-bdb5-c6d1dc558782"></a>
#### MirrorFace · G1054

`relationship--23d11b47-6a99-47ee-bdb5-c6d1dc558782` @ 2026-07-31T18:48:08.311Z · catalog only.

Subject revision · `intrusion-set--8cf6e33b-b6ef-4a1f-a77c-0ecdde93161f` @ 2026-07-31T18:48:07.598Z. Technique revision · `attack-pattern--c1b68a96-3c48-49ea-a6c0-9b27359f9c19` @ 2026-05-12T15:12:00.713Z.

- [LANG-TEST](#LANG-TEST) · **Application language configuration** (catalog). The reported activity deployed code to check for particular Office settings. The evidence has application scope.

Catalog qualification · A system-wide language setting and a successful test are not established.

**ITOCHU LODEINFO JAN 2024** · attribution or scope challenged. ITOCHU. (2024, January 24). The Endless Struggle Against APT10: Insights from LODEINFO v0.6.6 - v0.7.3 Analysis. Retrieved April 17, 2026.

Citation `relationship--23d11b47-6a99-47ee-bdb5-c6d1dc558782@2026-07-31T18:48:08.311Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · The Endless Struggle Against APT10: Insights from LODEINFO v0.6.6 - v0.7.3 Analysis - Researcher Blog - ITOCHU Cyber &amp; Intelligence Inc..

153 parsed blocks · 3 topical · 3 selected for contextual review.
[Cited source](<https://blog-en.itochuci.co.jp/entry/2024/01/24/134100>) · [Returned location](<https://blog-en.itochuci.co.jp/entry/2024/01/24/134100>) · HTTP 200 · 2026-12-10T18:25:32.598461+00:00.
Edition SHA-256 · `d4f118a0c3403ec2c025d3054bec19a025a8acc0fe430e278c4f6aded99b31d1`.

**Scope challenge** · The passage supports an Office setting check by a particular document version. It does not independently attribute deployment of that sample to MirrorFace; the reference names several entities.

<a id="relationship--d90f6beb-0936-40ca-b38c-269094d4ed02"></a>
#### Misdat · S0083

`relationship--d90f6beb-0936-40ca-b38c-269094d4ed02` @ 2026-04-29T14:23:06.221Z · catalog only.

Subject revision · `malware--0db09158-6e48-4e7c-8ce7-2b10b9c0c039` @ 2025-04-16T20:37:55.806Z. Technique revision · `attack-pattern--c1b68a96-3c48-49ea-a6c0-9b27359f9c19` @ 2026-05-12T15:12:00.713Z.

- [LANG-TEST](#LANG-TEST) · **Attempted keyboard-type classification** (catalog). The procedure attributes an attempt to determine whether the host had a particular keyboard type. Success is unspecified.

**Cylance Dust Storm** · candidates unconfirmed. Gross, J. (2016, February 23). Operation Dust Storm. Retrieved December 22, 2021.

Citation `relationship--d90f6beb-0936-40ca-b38c-269094d4ed02@2026-04-29T14:23:06.221Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · DUST O P E R AT I O N 砂嵐大作戦 STORM By Jon Gross and the Cylance SPEAR™ Team OPERATION DUST STORM 1.

57 parsed blocks · 2 topical · 2 selected for contextual review.
[Cited source](<https://s7d2.scene7.com/is/content/cylance/prod/cylance-web/en-us/resources/knowledge-center/resource-library/reports/Op_Dust_Storm_Report.pdf>) · [Returned location](<https://s7d2.scene7.com/is/content/cylance/prod/cylance-web/en-us/resources/knowledge-center/resource-library/reports/Op_Dust_Storm_Report.pdf>) · HTTP 200 · 2026-12-10T18:25:37.273800+00:00.
Edition SHA-256 · `c9b9df416a36c678f5e9d2e8ca86f43bc016a298384da9ba4d2cf055fae4ceb7`.

**Candidate review** · The Operation Dust Storm PDF snippets show a language preference in recorded request headers. They do not establish that Misdat inspected a keyboard type or that the header value came from the host.

<a id="relationship--29639eea-ddaf-44ce-95d3-053ba8a9eeb9"></a>
#### Mispadu · S1122

`relationship--29639eea-ddaf-44ce-95d3-053ba8a9eeb9` @ 2026-04-29T14:23:05.961Z · catalog only.

Subject revision · `malware--4e6464d2-69df-4e56-8d4c-1973f84d7b80` @ 2024-04-18T14:15:33.229Z. Technique revision · `attack-pattern--c1b68a96-3c48-49ea-a6c0-9b27359f9c19` @ 2026-05-12T15:12:00.713Z.

- [LANG-TEST](#LANG-TEST) · **System language identifier criterion** (catalog). The description names a check of the compromised system’s language identifier against a criterion.
- [LANG-DECISION](#LANG-DECISION) · **Continuation depends on satisfying the criterion** (catalog). The same entry says execution terminates when the language criterion is unmet.

**Segurança Informática URSA Sophisticated Loader 2020** · unavailable. Pedro Tavares (Segurança Informática). (2020, September 15). Threat analysis: The emergent URSA trojan impacts many countries using a sophisticated loader. Retrieved March 13, 2024.

Citation `relationship--29639eea-ddaf-44ce-95d3-053ba8a9eeb9@2026-04-29T14:23:05.961Z/external_references/0` · 1 description marker(s).

Identity · HTTP 403. Observed title · —.

0 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://seguranca-informatica.pt/threat-analysis-the-emergent-ursa-trojan-impacts-many-countries-using-a-sophisticated-loader/>) · [Returned location](<https://seguranca-informatica.pt/threat-analysis-the-emergent-ursa-trojan-impacts-many-countries-using-a-sophisticated-loader/>) · HTTP 403 · 2026-12-10T18:26:03.441071+00:00.

**SCILabs Malteiro 2021** · unavailable. SCILabs. (2021, December 23). Cyber Threat Profile Malteiro. Retrieved March 13, 2024.

Citation `relationship--29639eea-ddaf-44ce-95d3-053ba8a9eeb9@2026-04-29T14:23:05.961Z/external_references/1` · 1 description marker(s).

Identity · redirect outside bibliography/publisher HTTPS scope. Observed title · —.

0 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://blog.scilabs.mx/en/cyber-threat-profile-malteiro/>) · [Returned location](<https://blog.scilabs.mx/en/2021/12/23/cyber-threat-profile-malteiro/>) · HTTP 302 · 2026-12-10T18:25:35.485666+00:00.

<a id="relationship--746c2ff0-e5a1-494f-a9c9-bc45faceb5c5"></a>
#### Neoichor · S0691

`relationship--746c2ff0-e5a1-494f-a9c9-bc45faceb5c5` @ 2026-04-29T14:23:06.084Z · catalog only.

Subject revision · `malware--4d7bf2ac-f953-4907-b114-be44dc174d67` @ 2025-04-16T20:38:06.261Z. Technique revision · `attack-pattern--c1b68a96-3c48-49ea-a6c0-9b27359f9c19` @ 2026-05-12T15:12:00.713Z.

- [LANG-READ](#LANG-READ) · **Host system language identification** (catalog). The capability is to identify system language on a compromised host. The catalog does not name a decision.

**Microsoft NICKEL December 2021** · attribution or scope challenged. MSTIC. (2021, December 6). NICKEL targeting government organizations across Latin America and Europe. Retrieved March 18, 2022.

Citation `relationship--746c2ff0-e5a1-494f-a9c9-bc45faceb5c5@2026-04-29T14:23:06.084Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · NICKEL targeting government organizations across Latin America and Europe \| Microsoft Security Blog.

190 parsed blocks · 1 topical · 1 selected for contextual review.
[Cited source](<https://www.microsoft.com/security/blog/2021/12/06/nickel-targeting-government-organizations-across-latin-america-and-europe>) · [Returned location](<https://www.microsoft.com/en-us/security/blog/2021/12/06/nickel-targeting-government-organizations-across-latin-america-and-europe/>) · HTTP 200 · 2026-12-10T18:25:25.892061+00:00.
Edition SHA-256 · `8490a538941492e923bea9aa565fd734972ae85d17d088bc3aa43d4f1ef9ba41`.

**Scope challenge** · Microsoft lists a system language identifier for NICKEL implants as a class. Neoichor is one of several named families; the topical list item supplies no family-specific attribution.

<a id="relationship--51eb6034-e6a2-4917-9276-65eb157afacc"></a>
#### Operation Digital Eye · C0061

`relationship--51eb6034-e6a2-4917-9276-65eb157afacc` @ 2026-07-31T18:47:24.480Z · catalog only.

Subject revision · `campaign--75ea699b-bff5-4541-b9b7-df4996c9db3c` @ 2026-07-31T18:47:23.901Z. Technique revision · `attack-pattern--c1b68a96-3c48-49ea-a6c0-9b27359f9c19` @ 2026-05-12T15:12:00.713Z.


Catalog qualification · The catalog reports use of the organization’s local language in naming. It supplies no host-language discovery procedure, test or result.

Alternatives · An already-known organizational language could account for the localized naming.

**sentinelone operationDigitalEye Dec 2024** · unavailable. Aleksandar Milenkoski, Luigi Martire. (2024, December 10). Operation Digital Eye \| Chinese APT Compromises Critical Digital Infrastructure via Visual Studio Code Tunnels. Retrieved February 27, 2025.

Citation `relationship--51eb6034-e6a2-4917-9276-65eb157afacc@2026-07-31T18:47:24.480Z/external_references/0` · 1 description marker(s).

Identity · HTTP 429. Observed title · —.

0 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://www.sentinelone.com/labs/operation-digital-eye-chinese-apt-compromises-critical-digital-infrastructure-via-visual-studio-code-tunnels/>) · [Returned location](<https://www.sentinelone.com/labs/operation-digital-eye-chinese-apt-compromises-critical-digital-infrastructure-via-visual-studio-code-tunnels/>) · HTTP 429 · 2026-12-10T18:26:03.526119+00:00.

<a id="relationship--04791b5e-1795-4a1c-a10d-71f919fc420e"></a>
#### Operation Dream Job · C0022

`relationship--04791b5e-1795-4a1c-a10d-71f919fc420e` @ 2026-07-31T21:14:22.369Z · catalog only.

Subject revision · `campaign--0257b35b-93ef-4a70-80dd-ad5258e6045b` @ 2026-07-31T21:14:21.859Z. Technique revision · `attack-pattern--c1b68a96-3c48-49ea-a6c0-9b27359f9c19` @ 2026-05-12T15:12:00.713Z.

- [LANG-DECISION](#LANG-DECISION) · **Designed nonexecution under a preference condition** (catalog). The campaign attribution describes deployed software designed to withhold execution under a Windows language-preference condition. This is a design claim.

Catalog qualification · The description does not identify a read or an observed branch outcome.

**ClearSky Lazarus Aug 2020** · unreadable. ClearSky Research Team. (2020, August 13). Operation 'Dream Job' Widespread North Korean Espionage Campaign. Retrieved December 20, 2021.

Citation `relationship--04791b5e-1795-4a1c-a10d-71f919fc420e@2026-07-31T21:14:22.369Z/external_references/0` · 1 description marker(s).

Identity · no native text blocks. Observed title · —.

0 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://www.clearskysec.com/wp-content/uploads/2020/08/Dream-Job-Campaign.pdf>) · [Returned location](<https://www.clearskysec.com/wp-content/uploads/2020/08/Dream-Job-Campaign.pdf>) · HTTP 200 · 2026-12-10T18:24:53.430360+00:00.
Edition SHA-256 · `d02032286070b4dd9d8fbd985a7bdca8af8edf52b89ff177db3bfcb2c8a9c43d`.

<a id="relationship--39aa1d6a-fbd7-40cf-90ea-4e83ba2c45cd"></a>
#### PUBLOAD · S1228

`relationship--39aa1d6a-fbd7-40cf-90ea-4e83ba2c45cd` @ 2026-04-29T14:23:05.999Z · catalog only.

Subject revision · `malware--3824852d-1957-4712-9da0-38143723c060` @ 2026-05-12T15:12:00.733Z. Technique revision · `attack-pattern--c1b68a96-3c48-49ea-a6c0-9b27359f9c19` @ 2026-05-12T15:12:00.713Z.

- [LANG-READ](#LANG-READ) · **Supported language settings** (catalog). The entry attributes checking supported languages to the software, so the subject matter is the supported configuration.

Catalog qualification · A test for particular supported values and a fuller inventory are both possible.

Alternatives · An inventory interpretation would require evidence of which collection entries were enumerated.

**CSIRT CTI MUSTANG PANDA PUBLOAD TONESHELL JAN 2024** · identity open. CSIRT CTI. (2024, January 23). Stately Taurus Targets Myanmar Amidst Concerns over Military Junta’s Handling of Rebel Attacks. Retrieved August 4, 2025.

Citation `relationship--39aa1d6a-fbd7-40cf-90ea-4e83ba2c45cd@2026-04-29T14:23:05.999Z/external_references/0` · 1 description marker(s).

Identity · observed title differs from bibliography. Observed title · LIGACIPUTRA : Markas Elite Game Online dengan Pelayanan Kelas Atas 24.

66 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://csirt-cti.net/2024/01/23/stately-taurus-targets-myanmar/>) · [Returned location](<https://csirt-cti.net/2024/01/23/stately-taurus-targets-myanmar/>) · HTTP 200 · 2026-12-10T18:26:03.568778+00:00.
Edition SHA-256 · `8129083c2804efc47dbdde9d3ee9dceafe95b21741ecd1a15d81fa3b9b978cd9`.

<a id="relationship--7e3b8db0-f8bf-4f61-bfc8-b87b5e42a998"></a>
#### RedLine Stealer · S1240

`relationship--7e3b8db0-f8bf-4f61-bfc8-b87b5e42a998` @ 2026-04-29T14:23:06.098Z · report passage.

Subject revision · `malware--8c8e8b01-b4b1-479b-a7a9-78c40a12b916` @ 2025-10-24T03:03:55.275Z. Technique revision · `attack-pattern--c1b68a96-3c48-49ea-a6c0-9b27359f9c19` @ 2026-05-12T15:12:00.713Z.

- [LANG-READ](#LANG-READ) · **Default language within a multi-field retrieval** (catalog and report). The entry attributes the capability to retrieve the system default language and a separate time-zone value. The default-language field is in scope.

**Splunk RedLine Stealer June 2023** · passage supported. Splunk Threat Research Team. (2023, June 1). Do Not Cross The 'RedLine' Stealer: Detections and Analysis. Retrieved September 17, 2025.

Citation `relationship--7e3b8db0-f8bf-4f61-bfc8-b87b5e42a998@2026-04-29T14:23:06.098Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · Do Not Cross The 'RedLine' Stealer: Detections and Analysis \| Splunk.

141 parsed blocks · 3 topical · 3 selected for contextual review.
[Cited source](<https://www.splunk.com/en_us/blog/security/do-not-cross-the-redline-stealer-detections-and-analysis.html>) · [Returned location](<https://www.splunk.com/en_us/blog/security/do-not-cross-the-redline-stealer-detections-and-analysis.html>) · HTTP 200 · 2026-12-10T18:25:49.544097+00:00.
Edition SHA-256 · `dc59dc843e0229248ca9c308ff015848a280bb93aad229fb2745dc8eda1cc10b`.

**Source reports** · The report lists system default language retrieval among RedLine Stealer’s functions.
MC warrant · supported · [LANG-READ](#LANG-READ) · elements m. The functions table describes a capability, without a recorded value or an observed retrieval on a particular host.
Passage · /html[1]/body[1]/main[1]/div[1]/div[1]/div[4] · normalized characters [0, 96) · `6ae1a7bfabbd51030a617ab1` · parser atlas-html-blocks/1 · block SHA-256 `148fc55752a6da2337d588de8fb78ee178bf35a4be9fb28f841e185ae43cdcb4`.

**Source reports** · A separate row lists obtaining an installed input language as a RedLine Stealer capability.
MC warrant · supported · [LANG-READ](#LANG-READ) · elements m. Input language is distinct from the system default. The row does not establish that these settings coincide.
Passage · /html[1]/body[1]/main[1]/div[1]/div[1]/div[13] · normalized characters [0, 57) · `aea857ade15e62be2813b092` · parser atlas-html-blocks/1 · block SHA-256 `1bf24194185b4f2c8ea3c26913fccb4796cae0a38f3cd02ade513065633a9794`.

<a id="relationship--b6bce22a-7318-483d-a7dc-0edf32814ee5"></a>
#### REvil · S0496

`relationship--b6bce22a-7318-483d-a7dc-0edf32814ee5` @ 2026-04-29T14:23:06.175Z · report passage.

Subject revision · `malware--ac61f1f9-7bb1-465e-9b8a-c2ce8e88baf5` @ 2025-10-22T02:14:27.600Z. Technique revision · `attack-pattern--c1b68a96-3c48-49ea-a6c0-9b27359f9c19` @ 2026-05-12T15:12:00.713Z.

- [LANG-READ](#LANG-READ) · **User and system interface-language settings** (catalog and report). The entry says the software can check user and system default interface languages.
- [LANG-DECISION](#LANG-DECISION) · **Language match conditions process termination** (catalog). The entry states that a matching language results in process termination.

**Kaspersky Sodin July 2019** · passage supported. Mamedov, O, et al. (2019, July 3). Sodin ransomware exploits Windows vulnerability and processor architecture. Retrieved August 4, 2020.

Citation `relationship--b6bce22a-7318-483d-a7dc-0edf32814ee5@2026-04-29T14:23:06.175Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · Sodin ransomware exploits Windows vulnerability and processor architecture \| Securelist.

148 parsed blocks · 3 topical · 3 selected for contextual review.
[Cited source](<https://securelist.com/sodin-ransomware/91473/>) · [Returned location](<https://securelist.com/sodin-ransomware/91473/>) · HTTP 200 · 2026-12-10T18:25:51.196859+00:00.
Edition SHA-256 · `951434d5542aabd2b5eee294f7373309876032b44232483732e50ef3d054edaa`.

**Source reports** · The report says Sodin, identified by the authors as REvil, checks system language and available keyboard layouts.
MC warrant · partial · [LANG-READ](#LANG-READ) · elements m. This passage supports inspecting those settings; it does not itself establish termination, a returned value, or exhaustive enumeration.
Passage · /html[1]/body[1]/main[1]/section[2]/div[1]/article[1]/div[1]/div[1]/div[1]/div[1]/div[1]/div[2]/div[1]/p[57] · normalized characters [0, 99) · `f7a584fcb45a02054d9317ee` · parser atlas-html-blocks/1 · block SHA-256 `6ba224449bd9d5d3abb41f329fb1b85aca60bb7b10c63755323df47108d56db6`.

<a id="relationship--4e1f3e6e-33b5-475d-b19b-d9a43227cf1c"></a>
#### Ryuk · S0446

`relationship--4e1f3e6e-33b5-475d-b19b-d9a43227cf1c` @ 2026-04-29T14:23:06.031Z · catalog only.

Subject revision · `malware--a020a61c-423f-4195-8c46-ba1d21abba37` @ 2025-04-22T22:21:23.589Z. Technique revision · `attack-pattern--c1b68a96-3c48-49ea-a6c0-9b27359f9c19` @ 2026-05-12T15:12:00.713Z.

- [LANG-READ](#LANG-READ) · **System installation-language value** (catalog). The entry reports an observed query for the installed system language value.
- [LANG-DECISION](#LANG-DECISION) · **Observed query with a conditional stop rule** (catalog). The procedure states a condition on the value under which execution stops. It does not report a specific matched execution.

**CrowdStrike Ryuk January 2019** · attribution or scope challenged. Hanel, A. (2019, January 10). Big Game Hunting with Ryuk: Another Lucrative Targeted Ransomware. Retrieved May 12, 2020.

Citation `relationship--4e1f3e6e-33b5-475d-b19b-d9a43227cf1c@2026-04-29T14:23:06.031Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · What is Ryuk Ransomware? The Complete Breakdown.

145 parsed blocks · 2 topical · 2 selected for contextual review.
[Cited source](<https://www.crowdstrike.com/blog/big-game-hunting-with-ryuk-another-lucrative-targeted-ransomware/>) · [Returned location](<https://www.crowdstrike.com/en-us/blog/big-game-hunting-with-ryuk-another-lucrative-targeted-ransomware/>) · HTTP 200 · 2026-12-10T18:26:03.604483+00:00.
Edition SHA-256 · `2a12e68b57e8e682c624ca07f89d09542c0c9719646105ad9621b15f686d7647`.

**Scope challenge** · The directly described installation-language check and exit belong to Hermes. The source discusses both Hermes and Ryuk, so the Hermes example cannot independently establish the mechanism for Ryuk.

<a id="relationship--602c1dc8-314c-4149-805a-a9a741aa074e"></a>
#### S-Type · S0085

`relationship--602c1dc8-314c-4149-805a-a9a741aa074e` @ 2026-04-29T14:23:06.056Z · catalog only.

Subject revision · `malware--66b1dcde-17a0-4c7b-95fa-b08d430c2131` @ 2025-04-16T20:38:13.738Z. Technique revision · `attack-pattern--c1b68a96-3c48-49ea-a6c0-9b27359f9c19` @ 2026-05-12T15:12:00.713Z.

- [LANG-TEST](#LANG-TEST) · **Attempted keyboard-type classification** (catalog). The entry reports an attempt to identify a particular keyboard configuration. It supplies no match result.

**Cylance Dust Storm** · candidates unconfirmed. Gross, J. (2016, February 23). Operation Dust Storm. Retrieved December 22, 2021.

Citation `relationship--602c1dc8-314c-4149-805a-a9a741aa074e@2026-04-29T14:23:06.056Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · DUST O P E R AT I O N 砂嵐大作戦 STORM By Jon Gross and the Cylance SPEAR™ Team OPERATION DUST STORM 1.

57 parsed blocks · 2 topical · 2 selected for contextual review.
[Cited source](<https://s7d2.scene7.com/is/content/cylance/prod/cylance-web/en-us/resources/knowledge-center/resource-library/reports/Op_Dust_Storm_Report.pdf>) · [Returned location](<https://s7d2.scene7.com/is/content/cylance/prod/cylance-web/en-us/resources/knowledge-center/resource-library/reports/Op_Dust_Storm_Report.pdf>) · HTTP 200 · 2026-12-10T18:25:37.273800+00:00.
Edition SHA-256 · `c9b9df416a36c678f5e9d2e8ca86f43bc016a298384da9ba4d2cf055fae4ceb7`.

**Candidate review** · The same campaign PDF excerpts show request-header text. They neither identify S-Type as its producer nor link the language string to an attempted test of a host keyboard.

<a id="relationship--dbe09d1f-9826-448d-83e0-5712f575fe76"></a>
#### SharpStage · S0546

`relationship--dbe09d1f-9826-448d-83e0-5712f575fe76` @ 2026-04-29T14:23:06.225Z · report passage.

Subject revision · `malware--0ba9281c-93fa-4b29-8e9e-7ef918c7b13a` @ 2025-04-25T14:42:40.376Z. Technique revision · `attack-pattern--c1b68a96-3c48-49ea-a6c0-9b27359f9c19` @ 2026-05-12T15:12:00.713Z.

- [LANG-TEST](#LANG-TEST) · **Installed language presence** (catalog and report). The entry reports code that checks whether a language is installed. It separately describes the affected user population.

Catalog qualification · A population description alone does not establish a software action conditioned on a test result.

**BleepingComputer Molerats Dec 2020** · passage supported. Ilascu, I. (2020, December 14). Hacking group’s new malware abuses Google and Facebook services. Retrieved December 28, 2020.

Citation `relationship--dbe09d1f-9826-448d-83e0-5712f575fe76@2026-04-29T14:23:06.225Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · Hacking group’s new malware abuses Google and Facebook services.

65 parsed blocks · 1 topical · 1 selected for contextual review.
[Cited source](<https://www.bleepingcomputer.com/news/security/hacking-group-s-new-malware-abuses-google-and-facebook-services/>) · [Returned location](<https://www.bleepingcomputer.com/news/security/hacking-group-s-new-malware-abuses-google-and-facebook-services/>) · HTTP 200 · 2026-12-10T18:25:55.041157+00:00.
Edition SHA-256 · `e3b8a23f7971268955487c834fe942a44c0f2d3c42e484c4c6260f87cb3054f7`.

**Source reports** · The publisher attributes an installed-language check to two backdoors previously identified as SharpStage and DropBook.
MC warrant · partial · [LANG-TEST](#LANG-TEST) · elements m. This is a secondary account of another research team’s findings and supplies no host-level outcome.
Passage · /html[1]/body[1]/div[1]/section[3]/div[1]/div[1]/div[1]/div[1]/article[1]/div[1]/div[2]/p[20] · normalized characters [0, 264) · `98c8efbe4f8d457d4e6a3484` · parser atlas-html-blocks/1 · block SHA-256 `d931516b5d61ff25c2b2fe7fdc2dd35ec2a36025c7dec80f4e40a01a3ec1ed6c`.

<a id="relationship--392980d3-6cac-4740-824c-4911ab10f135"></a>
#### Spark · S0543

`relationship--392980d3-6cac-4740-824c-4911ab10f135` @ 2026-04-29T14:23:05.998Z · report passage.

Subject revision · `malware--03ea629c-517a-41e3-94f8-c7e5368cf8f4` @ 2025-04-25T14:42:31.753Z. Technique revision · `attack-pattern--c1b68a96-3c48-49ea-a6c0-9b27359f9c19` @ 2026-05-12T15:12:00.713Z.

- [LANG-TEST](#LANG-TEST) · **Agreement with a criterion in two language indicators** (catalog and report). The software reportedly checked keyboard and locale evidence against a language criterion before execution.
- [LANG-DECISION](#LANG-DECISION) · **Check treated as a prerequisite to execution** (catalog and report). The entry ties satisfying the criterion to proceeding with execution.

Catalog qualification · No actual branch outcome or behavior on an unmatched host is specified.

**Unit42 Molerat Mar 2020** · passage supported. Falcone, R., et al. (2020, March 3). Molerats Delivers Spark Backdoor to Government and Telecommunications Organizations. Retrieved December 14, 2020.

Citation `relationship--392980d3-6cac-4740-824c-4911ab10f135@2026-04-29T14:23:05.998Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · Molerats Delivers Spark Backdoor to Government and Telecommunications Organizations.

468 parsed blocks · 3 topical · 3 selected for contextual review.
[Cited source](<https://unit42.paloaltonetworks.com/molerats-delivers-spark-backdoor/>) · [Returned location](<https://unit42.paloaltonetworks.com/molerats-delivers-spark-backdoor/>) · HTTP 200 · 2026-12-10T18:25:56.923421+00:00.
Edition SHA-256 · `11a43bb090fdc90c21452aba57c09201d4d576d3f130c23dcfd2c77e0c2b2fdb`.

**Source reports** · The analyzed Spark payload checks keyboard and language information. The report says execution is withheld when its condition fails.
MC warrant · supported · [LANG-TEST](#LANG-TEST), [LANG-DECISION](#LANG-DECISION) · elements m, Q. Both the components and the behavior are scoped to the analyzed sample.
Passage · /html[1]/body[1]/main[1]/section[2]/div[1]/div[1]/div[1]/div[1]/div[1]/p[54] · normalized characters [0, 468) · `4f87fd7f650d33b4ff0aa651` · parser atlas-html-blocks/1 · block SHA-256 `b2229a26962fcb233553ebae8ed62f6db382239739c1bcefde5559c0a0dbd1db`.

<a id="relationship--be1a4757-08b1-4fdc-95b5-cb3cc57da2d3"></a>
#### StealBit · S1200

`relationship--be1a4757-08b1-4fdc-95b5-cb3cc57da2d3` @ 2026-04-29T14:23:06.185Z · catalog only.

Subject revision · `malware--cf8b27df-c494-4a0c-b093-556a80ad2bcf` @ 2025-01-29T20:17:12.643Z. Technique revision · `attack-pattern--c1b68a96-3c48-49ea-a6c0-9b27359f9c19` @ 2026-05-12T15:12:00.713Z.

- [LANG-ASSOCIATION](#LANG-ASSOCIATION) · **Default language as a location proxy** (catalog). The software is credited with an ability to infer a system location from the default language.
- [LANG-DECISION](#LANG-DECISION) · **Inferred regional association conditions execution** (catalog). The entry relates the inferred association to a stated condition for withholding execution.

Catalog qualification · The evidence does not verify geography or a runtime outcome.

**Cybereason StealBit Exfiltration Tool** · identity open. Cybereason Global SOC Team. (n.d.). THREAT ANALYSIS REPORT: Inside the LockBit Arsenal - The StealBit Exfiltration Tool. Retrieved January 29, 2025.

Citation `relationship--be1a4757-08b1-4fdc-95b5-cb3cc57da2d3@2026-04-29T14:23:06.185Z/external_references/0` · 1 description marker(s).

Identity · observed title differs from bibliography. Observed title · SpiderLabs Blog.

87 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://www.cybereason.com/blog/research/threat-analysis-report-inside-the-lockbit-arsenal-the-stealbit-exfiltration-tool>) · [Returned location](<https://www.levelblue.com/blogs/spiderlabs-blog>) · HTTP 200 · 2026-12-10T18:25:58.186613+00:00.
Edition SHA-256 · `a43268937c2fd76bfee947086fd65fde233a65674256b297648e2ede2b30f8fa`.

<a id="relationship--c4902c5f-62a8-4eb7-b86a-fb701ce8fc5f"></a>
#### Storm-0501 · G1053

`relationship--c4902c5f-62a8-4eb7-b86a-fb701ce8fc5f` @ 2026-07-31T18:48:03.939Z · catalog only.

Subject revision · `intrusion-set--7b404cd0-3ae9-41d4-90c0-023793d35d97` @ 2026-07-31T18:48:03.011Z. Technique revision · `attack-pattern--c1b68a96-3c48-49ea-a6c0-9b27359f9c19` @ 2026-05-12T15:12:00.713Z.

- [LANG-READ](#LANG-READ) · **System language codes** (catalog). The actor reportedly identified language codes on a compromised system.
- [LANG-TEST](#LANG-TEST) · **Language-code eligibility criterion** (catalog). The entry attributes checking those codes against a language restriction to the actor.

Catalog qualification · The procedure supplies a policy purpose without a specific action decision or observed regional identity.

Alternatives · A deployment decision might have consumed the classification.

**Avertium Storm-0501 Sabbath Ransomware Arcane January 2022** · unavailable. Avertium. (2022, January 11). An In-Depth Look at Ransomware Gang, Sabbath. Retrieved October 19, 2025.

Citation `relationship--c4902c5f-62a8-4eb7-b86a-fb701ce8fc5f@2026-07-31T18:48:03.939Z/external_references/0` · 1 description marker(s).

Identity · HTTP 404. Observed title · —.

0 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://www.avertium.com/resources/threat-reports/in-depth-look-at-sabbath-ransomware-gang>) · [Returned location](<https://www.avertium.com/resources/threat-reports/in-depth-look-at-sabbath-ransomware-gang>) · HTTP 404 · 2026-12-10T18:26:03.610360+00:00.

**Google Mandiant Storm-0501 Sabbath Ransomware November 2021** · attribution or scope challenged. Tyler McLellan, Brandan Schondorfer. (2021, November 29). Kitten.gif: Meet the Sabbath Ransomware Affiliate Program, Again. Retrieved October 19, 2025.

Citation `relationship--c4902c5f-62a8-4eb7-b86a-fb701ce8fc5f@2026-07-31T18:48:03.939Z/external_references/1` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · Kitten.gif: Meet the Sabbath Ransomware Affiliate Program, Again \| Google Cloud Blog.

164 parsed blocks · 3 topical · 3 selected for contextual review.
[Cited source](<https://cloud.google.com/blog/topics/threat-intelligence/sabbath-ransomware-affiliate/>) · [Returned location](<https://cloud.google.com/blog/topics/threat-intelligence/sabbath-ransomware-affiliate>) · HTTP 200 · 2026-12-10T18:26:03.665318+00:00.
Edition SHA-256 · `a11ff12bfe0c829a3e92e6b57e112ce3f9cb3e439d4d176cc96d3ccfae739fd2`.

**Scope challenge** · The passage concerns ROLLCOAST software. It does not independently establish a language assessment by the selected Storm-0501 actor.

<a id="relationship--bcf269ba-f79e-4bdf-bbcf-a8313dad7edd"></a>
#### StrelaStealer · S1183

`relationship--bcf269ba-f79e-4bdf-bbcf-a8313dad7edd` @ 2026-04-29T14:23:06.183Z · report passage.

Subject revision · `malware--951313b3-6064-4ce0-b4b6-a153c3973da7` @ 2025-03-10T18:57:36.697Z. Technique revision · `attack-pattern--c1b68a96-3c48-49ea-a6c0-9b27359f9c19` @ 2026-05-12T15:12:00.713Z.

- [LANG-READ](#LANG-READ) · **Input-layout evidence across variants** (catalog and report). The catalog describes variants checking the system language setting through keyboard layout or a similar source.
- [LANG-TEST](#LANG-TEST) · **The report describes inferring the language in use from the keyboard layout and withholding StrelaStealer execution on an unmatched configuration.** (report). The report describes inferring the language in use from the keyboard layout and withholding StrelaStealer execution on an unmatched configuration.
- [LANG-DECISION](#LANG-DECISION) · **The report describes inferring the language in use from the keyboard layout and withholding StrelaStealer execution on an unmatched configuration.** (report). The report describes inferring the language in use from the keyboard layout and withholding StrelaStealer execution on an unmatched configuration.
- [LANG-INVENTORY](#LANG-INVENTORY) · **The analysts describe a later Strela Stealer revision inspecting all installed layouts and, under a stated condition, comparing the default locale.** (report). The analysts describe a later Strela Stealer revision inspecting all installed layouts and, under a stated condition, comparing the default locale.

Catalog qualification · The check does not establish whether the implementation collected a value or tested for a particular one.

**Fortgale StrelaStealer 2023** · passage supported. Fortgale. (2023, September 18). StrelaStealer Malware Analysis. Retrieved December 31, 2024.

Citation `relationship--bcf269ba-f79e-4bdf-bbcf-a8313dad7edd@2026-04-29T14:23:06.183Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · StrelaStealer Malware Analysis.

55 parsed blocks · 4 topical · 4 selected for contextual review.
[Cited source](<https://fortgale.com/blog/malware-analysis/strelastealer-malware-analysis-2/>) · [Returned location](<https://fortgale.com/blog/malware-analysis/strelastealer-malware-analysis-2/>) · HTTP 200 · 2026-12-10T18:26:03.789964+00:00.
Edition SHA-256 · `3ccc563142ee1356f53ff53f8f876df30529e5c60e7392aa017d6bd7853f34c6`.

**Source reports** · The report describes inferring the language in use from the keyboard layout and withholding StrelaStealer execution on an unmatched configuration.
MC warrant · supported · [LANG-READ](#LANG-READ), [LANG-TEST](#LANG-TEST), [LANG-DECISION](#LANG-DECISION) · elements m, Q. The keyboard is a proxy for language use, not proof of user identity, system default or geography.
Passage · /html[1]/body[1]/main[1]/article[1]/div[2]/div[1]/div[1]/div[1]/div[1]/p[11] · normalized characters [0, 156) · `73c5d3a3d7c272f0a4aa7a6c` · parser atlas-html-blocks/1 · block SHA-256 `ac44f229922900af35fa24c7896e5c50c263af12f244c35a446cbd800d81b7ac`.

**IBM StrelaStealer 2024** · passage supported. Golo Mühr, Joe Fasulo &amp; Charlotte Hammond, IBM X-Force. (2024, November 12). Strela Stealer: Today’s invoice is tomorrow’s phish. Retrieved December 31, 2024.

Citation `relationship--bcf269ba-f79e-4bdf-bbcf-a8313dad7edd@2026-04-29T14:23:06.183Z/external_references/1` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · Strela Stealer: Today's invoice is tomorrow's phish \| IBM.

129 parsed blocks · 4 topical · 4 selected for contextual review.
[Cited source](<https://securityintelligence.com/x-force/strela-stealer-todays-invoice-tomorrows-phish/>) · [Returned location](<https://www.ibm.com/think/x-force/strela-stealer-todays-invoice-tomorrows-phish>) · HTTP 200 · 2026-12-10T18:25:58.514727+00:00.
Edition SHA-256 · `643f52f733a0c9c7506d38fa135aedcdc8416d8f6b9f63a2f228b4e14f12d7a4`.

**Source reports** · The researchers describe a keyboard-language check that limits execution of the 2024 Strela Stealer versions they discuss.
MC warrant · supported · [LANG-READ](#LANG-READ), [LANG-TEST](#LANG-TEST), [LANG-DECISION](#LANG-DECISION) · elements m, Q. The claim applies to the versions covered by this passage.
Passage · /html[1]/body[1]/c4d-video-cta-container[1]/div[3]/div[1]/div[4]/c4d-table-of-contents[1]/div[1]/div[1]/div[1]/div[49]/div[1]/p[1] · normalized characters [0, 195) · `bb00daff313881146c0103b9` · parser atlas-html-blocks/1 · block SHA-256 `75b9e10c6b198b25697fa860b08eca9cb988194e3aa7fd919c9d3bbab6cf2b83`.

**Source reports** · The analysts describe a later Strela Stealer revision inspecting all installed layouts and, under a stated condition, comparing the default locale.
MC warrant · supported · [LANG-READ](#LANG-READ), [LANG-TEST](#LANG-TEST), [LANG-INVENTORY](#LANG-INVENTORY) · elements m. The version-specific change concerns which settings are checked. The passage supplies no actual inventory or host result.
Passage · /html[1]/body[1]/c4d-video-cta-container[1]/div[3]/div[1]/div[4]/c4d-table-of-contents[1]/div[1]/div[1]/div[1]/div[51]/div[1]/p[1] · normalized characters [0, 518) · `69162bac70af90d4e6d8c74c` · parser atlas-html-blocks/1 · block SHA-256 `3b3c390576d6273514668c706bae503bf4f9a4709d1f2c0ec09260197b681e3c`.

<a id="relationship--cfed60a3-c288-4c12-bfe2-2c0234a3cfa7"></a>
#### SynAck · S0242

`relationship--cfed60a3-c288-4c12-bfe2-2c0234a3cfa7` @ 2026-04-29T14:23:06.210Z · report passage.

Subject revision · `malware--04227b24-7817-4de1-9050-b7b1b57f5866` @ 2025-04-25T14:42:32.305Z. Technique revision · `attack-pattern--c1b68a96-3c48-49ea-a6c0-9b27359f9c19` @ 2026-05-12T15:12:00.713Z.

- [LANG-INVENTORY](#LANG-INVENTORY) · **Enumeration of installed keyboard layouts** (catalog). The catalog explicitly says the software lists all installed keyboard layouts.
- [LANG-TEST](#LANG-TEST) · **Comparison across the enumerated collection** (catalog and report). The description separately states that the collected layouts are compared against a language-code criterion.
- [LANG-DECISION](#LANG-DECISION) · **Matched configuration conditions eventual exit** (catalog). The entry connects a match with a later exit and an absent downstream effect.

**SecureList SynAck Doppelgänging May 2018** · passage supported. Ivanov, A. et al. (2018, May 7). SynAck targeted ransomware uses the Doppelgänging technique. Retrieved May 22, 2018.

Citation `relationship--cfed60a3-c288-4c12-bfe2-2c0234a3cfa7@2026-04-29T14:23:06.210Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · SynAck targeted ransomware uses the Doppelgänging technique \| Securelist.

176 parsed blocks · 1 topical · 1 selected for contextual review.
[Cited source](<https://securelist.com/synack-targeted-ransomware-uses-the-doppelganging-technique/85431/>) · [Returned location](<https://securelist.com/synack-targeted-ransomware-uses-the-doppelganging-technique/85431/>) · HTTP 200 · 2026-12-10T18:25:58.536782+00:00.
Edition SHA-256 · `c0b0eb1bf24aabf3718c30d723fc00cfba5536152e5d30eb1dfc7f078c513da2`.

**Source reports** · The SynAck article refers to a language check before discussing a separate directory check.
MC warrant · partial · [LANG-TEST](#LANG-TEST) · elements m. The exit described here is tied to the directory check. This passage does not establish a language-conditioned exit or inventory.
Passage · /html[1]/body[1]/main[1]/section[2]/div[1]/article[1]/div[1]/div[1]/div[1]/div[1]/div[1]/div[2]/div[1]/p[26] · normalized characters [0, 387) · `885f5c0e9c2370cb30fae3ee` · parser atlas-html-blocks/1 · block SHA-256 `8a9f315b28b5159ea4dcd2d8c7d9e3352faa6f3968fb2e68be131df5746fc0e8`.

<a id="relationship--1878edcb-e458-494c-81a5-34d8a0390957"></a>
#### XCSSET · S0658

`relationship--1878edcb-e458-494c-81a5-34d8a0390957` @ 2026-04-29T14:23:05.938Z · report passage.

Subject revision · `malware--e14085cb-0e8d-4be6-92ba-e3b93ee5978f` @ 2025-04-04T17:39:46.453Z. Technique revision · `attack-pattern--c1b68a96-3c48-49ea-a6c0-9b27359f9c19` @ 2026-05-12T15:12:00.713Z.

- [LANG-READ](#LANG-READ) · **Host locale information** (catalog and report). The entry reports a host language and location check through a locale setting. The language value is in scope.

Catalog qualification · The entry does not distinguish a locale field from a separate inference about physical location.

Alternatives · A regional inference is possible if the software interpreted the locale as a location.

**trendmicro xcsset xcode project 2020** · passage supported. Mac Threat Response, Mobile Research Team. (2020, August 13). The XCSSET Malware: Inserts Malicious Code Into Xcode Projects, Performs UXSS Backdoor Planting in Safari, and Leverages Two Zero-day Exploits. Retrieved October 5, 2021.

Citation `relationship--1878edcb-e458-494c-81a5-34d8a0390957@2026-04-29T14:23:05.938Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · The XCSSET Malware: Inserts Malicious Code Into Xcode Projects, Performs UXSS Backdoor Planting in Safari, and Leverages Two Zero-day Exploits Appendix.

147 parsed blocks · 1 topical · 1 selected for contextual review.
[Cited source](<https://documents.trendmicro.com/assets/pdf/XCSSET_Technical_Brief.pdf>) · [Returned location](<https://documents.trendmicro.com/assets/pdf/XCSSET_Technical_Brief.pdf>) · HTTP 200 · 2026-12-10T18:26:02.316679+00:00.
Edition SHA-256 · `1e900fdc5cc074dff4c4b88849619056955dca19d13ae6608d39e287e31588d0`.

**Source reports** · The XCSSET analysis lists system language among the fields its analyzed code sends as basic system information.
MC warrant · partial · [LANG-READ](#LANG-READ) · elements Q. The preceding paragraph introduces the transmitted fields. Presence of the field supports availability to the sender, while its acquisition mechanism remains unknown.
Passage · page 8, paragraph 3 · normalized characters [0, 157) · `087a71bb54f14dba36f1d220` · parser atlas-pdf-native/1 · block SHA-256 `40b7d9f8e3b607122bf86b288d1d5dcea3d99338c1438eb857caecbc0d631a22`.

<a id="relationship--a5cbd480-0147-4e70-9551-03a2b5b8fdcb"></a>
#### Zeus Panda · S0330

`relationship--a5cbd480-0147-4e70-9551-03a2b5b8fdcb` @ 2026-04-29T14:23:06.151Z · report passage.

Subject revision · `malware--198db886-47af-4f4c-bff5-11b891f85946` @ 2024-04-10T20:31:00.234Z. Technique revision · `attack-pattern--c1b68a96-3c48-49ea-a6c0-9b27359f9c19` @ 2026-05-12T15:12:00.713Z.

- [LANG-READ](#LANG-READ) · **Keyboard mapping as a language indicator** (catalog and report). The description reports querying keyboard mapping to determine system language.
- [LANG-DECISION](#LANG-DECISION) · **Identified language conditions termination** (catalog and report). The same entry explicitly ties a detected language condition to termination.
- [LANG-TEST](#LANG-TEST) · **The report describes deriving a language indication from keyboard mapping and stopping under a language-related condition in a campaign associated with Zeus Panda.** (report). The report describes deriving a language indication from keyboard mapping and stopping under a language-related condition in a campaign associated with Zeus Panda.

**Talos Zeus Panda Nov 2017** · passage supported. Brumaghin, E., et al. (2017, November 02). Poisoning the Well: Banking Trojan Targets Google Search Results. Retrieved November 5, 2018.

Citation `relationship--a5cbd480-0147-4e70-9551-03a2b5b8fdcb@2026-04-29T14:23:06.151Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · Poisoning the Well: Banking Trojan Targets Google Search Results.

105 parsed blocks · 1 topical · 1 selected for contextual review.
[Cited source](<https://blog.talosintelligence.com/2017/11/zeus-panda-campaign.html#More>) · [Returned location](<https://blog.talosintelligence.com/zeus-panda-campaign/>) · HTTP 200 · 2026-12-10T18:26:02.680364+00:00.
Edition SHA-256 · `55e2d6f85615d528dba431bd17fbdba31c042a6f602d2f063d977dbf4f7fdd23`.

**Source reports** · The report describes deriving a language indication from keyboard mapping and stopping under a language-related condition in a campaign associated with Zeus Panda.
MC warrant · partial · [LANG-READ](#LANG-READ), [LANG-DECISION](#LANG-DECISION), [LANG-TEST](#LANG-TEST) · elements m, Q. The authors describe the campaign payload as an apparent new version and discuss its first-stage component.
Passage · /html[1]/body[1]/main[1]/div[1]/div[1]/div[1]/div[1]/article[1]/section[1]/div[1]/p[26] · normalized characters [0, 190) · `3f84212bd4cb54756461f19a` · parser atlas-html-blocks/1 · block SHA-256 `72520f9d272b5379a6d70ab141aefb654c0096fc34f181aaac1366d14e781fa5`.

## Method and limitations

Each literal procedure citation URL was queued once across techniques, with HTTP references requested over HTTPS. The acquisition ledger records redirects, unavailable targets and content digests. Parsed editions are keyed by byte digest. Title checks used the bibliography and a document heading, page title or PDF opening.

Literal review terms or the saved technique screen rank up to four blocks per matched citation, plus any recorded rereads. Analysts assign tags. Candidate matches never assign a maneuver. Element lists belong to the passage as a whole when it supports several tags.

Source coverage is bounded by access, title checks, native text and candidate selection. Open identities, scanned pages, figures, out-of-window passages, missing citations and unsupported attributions can conceal material evidence. Recall, independent human adjudication and formal MC conformance are unmeasured.

The fragment profile uses MC-SPEC 0.4.20 §§4.1–4.3, mc-core 0.4.20.2 and the separate 0.5.0-alpha.2 vocabulary. These are proposed schematic cores. The reference atlas supplied the analytical structure, while this roster determined the number of groups. No paid services were used.

[Pinned Enterprise STIX source](https://raw.githubusercontent.com/mitre-attack/attack-stix-data/f59b03ecf828579d5f9e93683ce25b7e2e5fd9d7/enterprise-attack/enterprise-attack-20.1.json). Bundle SHA-256 `539a843a7b53ed9749740b2123dddae3726b1a4831841c32aca740b011b910b5`.
