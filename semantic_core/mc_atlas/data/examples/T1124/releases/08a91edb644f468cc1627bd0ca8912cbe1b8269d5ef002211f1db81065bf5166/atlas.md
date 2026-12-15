# Procedure-to-maneuver evidence atlas

Enterprise ATT&CK 20.1 · 2026-12-14 · Frozen local snapshot.

Every active direct uses relationship from an active group, campaign, malware or tool to the named active technique was included at its exact Enterprise collection revision. Parent and child techniques have distinct rosters.

Catalog-only placements retain their original basis. Report-backed additions and challenges appear separately. One checked passage can support a narrower claim than the catalog procedure. ‘With report warrants’ counts distinct procedures with at least one retained source claim.

Each maneuver has a technique-local ID, required context, mechanism, result and boundary. Each membership represents one independently reviewed tag. Multiple tags imply no sequence. Unresolved procedures have no tags.

| Technique | Procedures reviewed | Placed | Multi-core | Memberships | Unplaced | With report warrants | Matched citation edges |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| [T1124 System Time Discovery](#T1124) | 104 | 102 | 42 | 150 | 2 | 55 | 76 / 119 |

<a id="T1124"></a>
## T1124 · System Time Discovery

102 procedures have a catalog-derived placement. With independently assessed report passages, 102 have a placement. 58 of 119 citation edges have at least one retained warrant. There are 63 distinct passage warrants.

Citation dispositions · 5 attribution or scope challenged, 16 identity open, 13 no topic match in parsed blocks, 58 passage supported, 24 unavailable, 1 unreadable, 2 wrong document.

<a id="T1124-clock"></a>
### Read a current clock or calendar field

Core `T1124-clock` · 79 distinct procedures.

- **P · Required context** A current-time representation is available to the querying component. Its authority and the caller's privilege can be unknown.
- **m · Abstract mechanism** Retrieve or format the current clock value or one of its calendar components.
- **Q · Resulting state** The requesting component has a value representing the current instant or a calendar field of that instant.

Grouping boundary · Local time, UTC, an epoch representation, date-only retrieval and differing interfaces preserve this result. An external reference with an explicit network dependency is a separate candidate.

Unknowns · Clock accuracy and synchronization, resolution, privileges, which clock supplied an unspecified reading.

**Implementation variants and member procedures**

- A separate AZORult analysis lists both local time and time zone among the host-profile fields the stealer collects. · [Azorult](#relationship--9d30b96a-6518-449e-a665-3033dfcb44db)
- Calendar date · [The White Company](#relationship--f368f221-bcd5-400d-b350-83173de26423), [Zebrocy](#relationship--07eea18c-048c-4187-a6f1-ca97e9bfc846)
- Calendar fields · [AsyncRAT](#relationship--18787e29-05a1-49c5-9b8b-0376ba020bd7), [ComRAT](#relationship--c7c1411a-42c8-4d7e-9b56-0465370759de), [Epic](#relationship--16f64842-8ba8-4827-a47f-e7d665f942ae)
- Current time value · [DCSrv](#relationship--5c6dfc28-fa7c-4941-a144-890a428f9951), [DUSTTRAP](#relationship--bed5ccbe-02dd-4736-ac42-ce0cce7f6dad), [FunnyDream](#relationship--856ebcb0-cfec-484a-a741-900bb4d7f38a), [LODEINFO](#relationship--81b91e10-b98a-4064-995b-b48aa8ccc897), [PowerDuke](#relationship--6b38f460-e309-4ab1-bbc9-bd0bb30f4af9), [Proxysvc](#relationship--d8427910-3c8f-4633-966f-e1a2a8d7c31c), [Shamoon](#relationship--0024d82d-97ea-4dc5-81a1-8738862e1f3b), [T9000](#relationship--0d2a66c5-fb8e-4cbb-9526-579b5c9c881c), [Torisma](#relationship--1a192f9a-d515-4d5c-9c52-e904bac96f61)
- Date and time value · [BADHATCH](#relationship--39f8de6f-9df3-4e6b-9076-bd3464a2d5d2), [Crimson](#relationship--4a5b8515-18ee-45bb-a1e7-48ede93bf56a), [GoldMax](#relationship--2ff84270-830f-4de8-b93c-4ee3a9a46781), [GravityRAT](#relationship--33e3573b-0f18-417c-be17-727863fc21ec), [Green Lambert](#relationship--e2250609-d3e3-4297-8564-aff8516f8dc3), [Okrum](#relationship--e6f9ae1e-7002-4c62-be60-f45eca42061e), [ShadowPad](#relationship--088c3553-db7f-4e97-9f32-75e483d59cba), [SHARPSTATS](#relationship--e0b5c501-c949-4b60-8e2e-37a584dba8fe), [StoneDrill](#relationship--54399f5a-a8ee-4f77-a363-23dd0033af12), [Stuxnet](#relationship--ce1c1257-f244-4844-8aa5-16992430f9ef), [WindTail](#relationship--ff019484-a6dc-4250-a9eb-9094f5c9d30f)
- Epoch value · [DarkGate](#relationship--b19ff9ec-1a64-4401-9bbd-e3af5a13ec7f)
- Event-time sample · [PAKLOG](#relationship--fd5f7b22-1af7-40f7-a43f-47fd6352c634)
- Host timestamp · [BeaverTail](#relationship--73fdccb0-fbf6-4d38-b935-65bb00fd193a), [NOKKI](#relationship--4d9b9464-1ade-45e9-9d7b-1c4c967abd81), [ShrinkLocker](#relationship--01091a22-80ad-490b-bcc6-5bb5c8b1c9c5), [SIGHTGRAB](#relationship--fe1e198f-8345-4301-a4a2-17c56de0fc52), [UPPERCUT](#relationship--242236fe-a0b6-4cf0-b604-beb57ce9925a)
- Interface unspecified · [Agent Tesla](#relationship--38248217-7c11-4ae9-a13e-7296dead0df8), [AppleSeed](#relationship--ec134ae1-153b-46bb-b5f8-d1b9ac5275df), [Astaroth](#relationship--04d60222-e8da-4de5-bc58-dcfae65986f5), [Bazar](#relationship--6d9f427b-f016-4100-a30a-c13648536e81), [Clambling](#relationship--b6f54741-1424-4a3c-b83e-1c94df063186), [HOPLIGHT](#relationship--d060e004-9eb7-425e-924c-0555fa80e083), [MoonWind](#relationship--77c63e89-71fe-47e3-babb-13e7722932ad), [QakBot](#relationship--401790f5-abf5-4523-ac98-b200d3b34a7e)
- Local time · [BendyBear](#relationship--c8a023b1-b472-40fc-98be-5709180e2628), [Bisonal](#relationship--e7622538-5858-4804-960e-e9ef427a1a43), [BLUELIGHT](#relationship--d1d27a0f-ae6d-4058-b0ad-581aaf939e4a), [build_downer](#relationship--56465210-d279-4982-a9fa-94a69f5b0b80), [ccf32](#relationship--3881653b-bd16-4eba-ab35-81da1872c5c8), [Egregor](#relationship--4467fb1b-60fe-4e13-a32a-8c1f60a66782), [InvisiMole](#relationship--e0292b89-50c2-4b62-8471-6a1b27dc7fc3), [Nightdoor](#relationship--8fe98ea7-6bdc-4584-8020-f6668a402a70), [TajMahal](#relationship--5c160f0c-1c12-4ab0-bd6e-a30f8d5bc168)
- Mechanism unspecified · [CURIUM](#relationship--83c913fb-b9e4-4468-b3e2-976d59e32e9c)
- Repeated sample · [AvosLocker](#relationship--f2ce9aae-bb45-4018-a5f3-922b9fcdf26a)
- Scripting interface · [Kimsuky](#relationship--ff10ec5e-5a02-4425-be2a-5e65325a94ee), [Metamorfo](#relationship--4a990ccb-7004-43b8-9328-37668e1a3b6d), [UNC3886](#relationship--be91925a-6d23-4d1d-a2e6-862ff823e010)
- Software-mediated read · [APT38](#relationship--7f6423c1-9b45-4265-a121-aae7a22b37d9), [Darkhotel](#relationship--9158696f-fdc6-4869-a395-5d94c7c13d26), [GRIFFON](#relationship--3ce0fee3-3ad5-49b9-8213-871484674d93), [Higaisa](#relationship--4113afe0-e84a-44ba-9180-3033de06d72e), [Lazarus Group](#relationship--d0327dce-ca02-48ba-8830-85fcc574113c), [Sidewinder](#relationship--10cf6efc-6415-4a80-834a-565057e76474), [ZIRCONIUM](#relationship--576c98f3-5753-4242-a5e3-7c0f769c27a1)
- Software-provided field · [PlugX](#relationship--44de6f93-f752-41cd-9372-0e0280c51ee9)
- System time interface · [DRATzarus](#relationship--52516649-550a-4930-8ed1-27391aad0379), [EvilBunny](#relationship--0c3f8b3b-a6a3-472c-b792-6f5c7ccfbb24), [StarProxy](#relationship--6e9690c6-f3d0-476a-969e-9d56e12c8b95), [TAINTEDSCRIBE](#relationship--bff9fc96-0b27-4c84-ad42-dcea53b907bf), [Vidar](#relationship--80d83fb7-2511-43cc-833a-6be1825a41ed)
- System utility · [BRONZE BUTLER](#relationship--6c053469-7bd4-4b55-90b2-289a09aa53fa), [Carbon](#relationship--40a2c8e2-df1c-41a8-beec-951214c8e101), [Chimera](#relationship--9736ff6e-3b76-47be-a523-3be6076ce5eb), [IOControl](#relationship--c2150a18-b5ef-4c79-84ea-b6f71b33ac5b), [Net](#relationship--12455fe5-42dd-420e-839e-8a96886488f7), [Operation Wocao](#relationship--30ee835f-64a1-4e14-8c9c-648e24fc9b0b), [SombRAT](#relationship--14e836d1-af9e-423e-8a8d-ad2ab169667f), [Taidoor](#relationship--08d7395b-b3e6-4ae2-be46-31347d1d5eaa), [Turla](#relationship--87b74ba7-99c4-464c-86d2-1dd8c8b578b1)
- UTC calendar field · [Conficker](#relationship--3074f3bd-5a30-4ad2-9a2c-45b1573a454e)
- UTC time value · [Zeus Panda](#relationship--9494b0d8-26d9-48ae-8dd1-c9d8966b23a0)

<a id="T1124-remote"></a>
### Consult a remote time reference

Core `T1124-remote` · 7 distinct procedures.

- **P · Required context** A remote time-information source is reachable and able to provide a response.
- **m · Abstract mechanism** Request a temporal reading from an external source.
- **Q · Resulting state** The requesting component has a reading attributed to the external reference.

Grouping boundary · The extra remote authority and response distinguish this from local clock access. Neither an accurate host reading nor an adjustment of the host clock follows.

Unknowns · Authority identity, remote clock accuracy, relationship between the remote reading and the victim's configured clock.

**Implementation variants and member procedures**

- A separate observed-command entry identifies a time query directed at another host. · [Chimera](#relationship--9736ff6e-3b76-47be-a523-3be6076ce5eb)
- External date reference · [Conficker](#relationship--3074f3bd-5a30-4ad2-9a2c-45b1573a454e)
- External time-information service · [Grandoreiro](#relationship--509a61b8-292e-4292-b4e8-c1c9901582ec)
- Network time query · [C0015](#relationship--c5e582d2-aea4-4828-8b9c-5bfe1ca72504), [Net](#relationship--12455fe5-42dd-420e-839e-8a96886488f7)
- The TajMahal module inventory describes checking a difference between local and internet time. · [TajMahal](#relationship--5c160f0c-1c12-4ab0-bd6e-a30f8d5bc168)
- The same report describes obtaining the time of day from a remote system for a scheduling calculation. · [Shamoon](#relationship--0024d82d-97ea-4dc5-81a1-8738862e1f3b)

<a id="T1124-zone"></a>
### Recover the configured time zone

Core `T1124-zone` · 16 distinct procedures.

- **P · Required context** Zone configuration or an equivalent host field is accessible.
- **m · Abstract mechanism** Read the configured zone or its representation.
- **Q · Resulting state** A zone value is available to the requester.

Grouping boundary · A zone is a setting governing interpretation of time. It does not supply an instant, a verified location, or the result of a comparison with an expected zone.

Unknowns · Representation, zone accuracy, physical location, privileges.

**Implementation variants and member procedures**

- Configuration and data-file inspection · [Mini Shai-Hulud](#relationship--6308284a-ac28-4943-b15f-368da34c01aa)
- Configuration read · [Azorult](#relationship--9d30b96a-6518-449e-a665-3033dfcb44db), [Cannon](#relationship--a3d44c1d-2833-4355-b560-2a7a4fcaac14), [DarkWatchman](#relationship--5113edc5-a4ee-4888-89b1-0c3353ea05da), [Epic](#relationship--16f64842-8ba8-4827-a47f-e7d665f942ae), [FELIXROOT](#relationship--8b6dbaf7-d578-4bc6-8f16-07e7c1aeedc8), [GlassWorm](#relationship--1b6ef810-3d1b-400e-88ea-171618266f54), [PowerDuke](#relationship--6b38f460-e309-4ab1-bbc9-bd0bb30f4af9), [Raccoon Stealer](#relationship--5779f61c-d06b-424d-92b9-3690e5d42a42), [RTM](#relationship--4c3890f0-378d-4cef-8db7-0258161ff3f7), [StrifeWater](#relationship--8dc0845d-c807-4e30-ac26-086f086b248f), [SVCReady](#relationship--9414386b-adbf-4117-ba5b-81a242714d83), [UPPERCUT](#relationship--242236fe-a0b6-4cf0-b604-beb57ce9925a), [Volt Typhoon](#relationship--3e0fc6a8-83df-41da-ac13-0e37e4cfe89f), [Zebrocy](#relationship--07eea18c-048c-4187-a6f1-ca97e9bfc846)
- Configuration utility · [IOControl](#relationship--c2150a18-b5ef-4c79-84ea-b6f71b33ac5b)

<a id="T1124-elapsed"></a>
### Read uptime or a relative counter

Core `T1124-elapsed` · 12 distinct procedures.

- **P · Required context** A readable runtime-duration field or a running counter with an origin is available.
- **m · Abstract mechanism** Sample the duration or counter.
- **Q · Resulting state** The requester has an elapsed-time value relative to the counter's reference point.

Grouping boundary · A relative reading cannot be placed on the calendar without an additional anchor. A historical start timestamp is a different object.

Unknowns · Counter origin when unspecified, overflow, units, relation to wall-clock time.

**Implementation variants and member procedures**

- A separate PowerDuke table entry defines its uptime result as seconds since boot. · [PowerDuke](#relationship--6b38f460-e309-4ab1-bbc9-bd0bb30f4af9)
- ESET lists calendar fields and a tick counter in the information structure returned by Korplug, a catalog alias for PlugX. · [PlugX](#relationship--44de6f93-f752-41cd-9372-0e0280c51ee9)
- Software-provided field · [BISCUIT](#relationship--7e2d9f42-18be-4b95-9300-db7d6afa50ec)
- The QakBot analysis describes an outbound information report carrying system time, device uptime and the program's own uptime. · [QakBot](#relationship--401790f5-abf5-4523-ac98-b200d3b34a7e)
- Tick counter · [DRATzarus](#relationship--52516649-550a-4930-8ed1-27391aad0379), [EvilBunny](#relationship--0c3f8b3b-a6a3-472c-b792-6f5c7ccfbb24), [KEYPLUG](#relationship--0f38f2dd-e2cf-4571-bb6c-065e50412bac), [Medusa Ransomware](#relationship--d4d8ec73-d3ac-481d-81f7-5066bf4e9579), [PUBLOAD](#relationship--d579558d-586a-4d4c-a10e-9860d61c7232)
- Uptime value · [BADHATCH](#relationship--39f8de6f-9df3-4e6b-9076-bd3464a2d5d2), [DarkWatchman](#relationship--5113edc5-a4ee-4888-89b1-0c3353ea05da), [SUNBURST](#relationship--544e4a14-6aae-4950-8fed-d1246a98ed06)

<a id="T1124-history"></a>
### Recover a timestamp for a prior event

Core `T1124-history` · 3 distinct procedures.

- **P · Required context** A record or exposed field links a past event to a stored time value.
- **m · Abstract mechanism** Retrieve the field representing the earlier build or start event.
- **Q · Resulting state** The requester has a timestamp associated with a prior event.

Grouping boundary · A prior event's time is recovered from an existing field. It need not equal current time or elapsed uptime.

Unknowns · Event identity for an unspecified start, trustworthiness and source of the historical timestamp.

**Implementation variants and member procedures**

- Build-time field · [PowerDuke](#relationship--6b38f460-e309-4ab1-bbc9-bd0bb30f4af9)
- Start-time field · [SILENTTRINITY](#relationship--6316bedb-6962-4da1-8714-08b414fa7c73)
- The GRIFFON reconnaissance-module analysis reports retrieval of the operating system's installation date and time. · [GRIFFON](#relationship--3ce0fee3-3ad5-49b9-8213-871484674d93)

<a id="T1124-decision"></a>
### Evaluate a temporal condition

Core `T1124-decision` · 9 distinct procedures.

- **P · Required context** A current calendar value or zone setting and a comparison criterion are available.
- **m · Abstract mechanism** Evaluate a schedule, threshold or zone predicate against that value.
- **Q · Resulting state** A match or eligibility result is available to the decision consumer.

Grouping boundary · The additional criterion and the Boolean result distinguish a check from a raw reading. Later behavior is a separate transition. Different criterion types may warrant separate records if their required states diverge.

Unknowns · Enforcement, clock reliability, success on any individual host, and whether one predicate spans multiple stages.

**Implementation variants and member procedures**

- Calendar-window comparison · [AsyncRAT](#relationship--18787e29-05a1-49c5-9b8b-0376ba020bd7), [build_downer](#relationship--56465210-d279-4982-a9fa-94a69f5b0b80), [ComRAT](#relationship--c7c1411a-42c8-4d7e-9b56-0465370759de)
- Threshold comparison · [DCSrv](#relationship--5c6dfc28-fa7c-4941-a144-890a428f9951), [DEADWOOD](#relationship--b59cba59-e191-4a12-aa82-1a74ec59df48), [GoldMax](#relationship--2ff84270-830f-4de8-b93c-4ee3a9a46781), [Shamoon](#relationship--0024d82d-97ea-4dc5-81a1-8738862e1f3b)
- Zone-configuration comparison · [OopsIE](#relationship--db4fbefd-e9ed-495a-89af-67c4b6780508)
- Zone-membership comparison · [CanisterWorm](#relationship--290c5e81-69e8-4ca1-983e-b24e675e7f89)

<a id="T1124-artifact"></a>
### Write temporal information into an artifact

Core `T1124-artifact` · 8 distinct procedures.

- **P · Required context** A time value and a writable representational field or artifact are available.
- **m · Abstract mechanism** Associate the temporal value with a stored event, log entry or artifact name.
- **Q · Resulting state** A record or named artifact carries a time association.

Grouping boundary · The written artifact distinguishes this from a transient read or an intended log entry. Writing a marker that contains no time field is outside this candidate.

Unknowns · Persistence duration, granularity, later recovery, whether writing succeeded on a given host.

**Implementation variants and member procedures**

- A file-monitoring component described in the FunnyDream toolset report saves the time of a completed listing for later comparisons. · [FunnyDream](#relationship--856ebcb0-cfec-484a-a741-900bb4d7f38a)
- Date-bearing filename · [DarkGate](#relationship--b19ff9ec-1a64-4401-9bbd-e3af5a13ec7f)
- Event-stamped record · [PAKLOG](#relationship--fd5f7b22-1af7-40f7-a43f-47fd6352c634)
- Log record · [DUSTTRAP](#relationship--bed5ccbe-02dd-4736-ac42-ce0cce7f6dad)
- The BLUELIGHT analysis describes screenshots given filenames that encode a timestamp. · [BLUELIGHT](#relationship--d1d27a0f-ae6d-4058-b0ad-581aaf939e4a)
- The researchers say ccf32 names a temporary directory using the calendar date derived from local time. · [ccf32](#relationship--3881653b-bd16-4eba-ab35-81da1872c5c8)
- Time-bearing directory name · [SIGHTGRAB](#relationship--fe1e198f-8345-4301-a4a2-17c56de0fc52)
- Time-bearing filename · [SystemBC](#relationship--17efbe51-6bd0-458f-98f3-f841b105d7bf)

<a id="T1124-transfer"></a>
### Include a temporal value in an outbound report

Core `T1124-transfer` · 11 distinct procedures.

- **P · Required context** A temporal value and an available reporting path exist.
- **m · Abstract mechanism** Include the value in a message or data transfer.
- **Q · Resulting state** An outbound report carries the temporal field.

Grouping boundary · The reporting path and outbound representation differ from a private read or a local artifact. Intended transmission alone is insufficient. Evidence for sending does not establish receipt.

Unknowns · Delivery, receiver interpretation, accuracy, and original clock or zone acquisition route.

**Implementation variants and member procedures**

- The InvisiMole analysis says a request from its RC2FM module carries a timestamp alongside a device identifier. · [InvisiMole](#relationship--e0292b89-50c2-4b62-8471-6a1b27dc7fc3)
- The LODEINFO analysis says the analyzed backdoor sends current time with its initial machine-information report. · [LODEINFO](#relationship--81b91e10-b98a-4064-995b-b48aa8ccc897)
- The QakBot analysis describes an outbound information report carrying system time, device uptime and the program's own uptime. · [QakBot](#relationship--401790f5-abf5-4523-ac98-b200d3b34a7e)
- The RTM technical report lists the host time zone in an information report sent after installation or relaunch. · [RTM](#relationship--4c3890f0-378d-4cef-8db7-0258161ff3f7)
- The report lists current time among the information its type 1 backdoor sends about the host. · [Clambling](#relationship--b6f54741-1424-4a3c-b83e-1c94df063186)
- Time carried with data · [BeaverTail](#relationship--73fdccb0-fbf6-4d38-b935-65bb00fd193a), [GoldMax](#relationship--2ff84270-830f-4de8-b93c-4ee3a9a46781), [Lazarus Group](#relationship--d0327dce-ca02-48ba-8830-85fcc574113c), [T9000](#relationship--0d2a66c5-fb8e-4cbb-9526-579b5c9c881c), [Zeus Panda](#relationship--9494b0d8-26d9-48ae-8dd1-c9d8966b23a0)
- Zone carried in report · [PipeMon](#relationship--96f5f2ec-28e6-4ed4-853e-9c6cadbe3dda)

<a id="T1124-derived"></a>
### Generate a value with a temporal input

Core `T1124-derived` · 5 distinct procedures.

- **P · Required context** A temporal value is available to a value-generating operation.
- **m · Abstract mechanism** Use it as an input to construct a distinct generated value.
- **Q · Resulting state** A derived value depends at least in part on the temporal input.

Grouping boundary · This scope ends at value generation. A record containing an unchanged time field and a verdict from a comparison have different effects. The equivalence of different derived-value types remains provisional.

Unknowns · Other inputs, determinism, uniqueness and subsequent use of any individual value.

**Implementation variants and member procedures**

- Calendar input to generated name · [Conficker](#relationship--3074f3bd-5a30-4ad2-9a2c-45b1573a454e)
- The ShadowPad analysis describes using the current calendar month and year to generate a name. · [ShadowPad](#relationship--088c3553-db7f-4e97-9f32-75e483d59cba)
- Time input to generated value · [ShrinkLocker](#relationship--01091a22-80ad-490b-bcc6-5bb5c8b1c9c5), [StarProxy](#relationship--6e9690c6-f3d0-476a-969e-9d56e12c8b95)
- Unit 42 reports that the BendyBear code uses current host time as an input to generating another value. · [BendyBear](#relationship--c8a023b1-b472-40fc-98be-5709180e2628)

### Procedures and evidence

<a id="relationship--38248217-7c11-4ae9-a13e-7296dead0df8"></a>
#### Agent Tesla · S0331

`relationship--38248217-7c11-4ae9-a13e-7296dead0df8` @ 2026-04-29T14:23:05.996Z · catalog only.

Subject revision · `malware--e7a5229f-05eb-440e-b982-9a6d2b2b87c8` @ 2025-04-16T20:38:40.678Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **Interface unspecified** (catalog). The catalog attributes a capability to collect the victim machine's timestamp. It does not identify a clock interface.

Catalog qualification · The inspected citation in the initial POC did not recover the named report.

**DigiTrust Agent Tesla Jan 2017** · wrong document. The DigiTrust Group. (2017, January 12). The Rise of Agent Tesla. Retrieved November 5, 2018.

Citation `relationship--38248217-7c11-4ae9-a13e-7296dead0df8@2026-04-29T14:23:05.996Z/external_references/0` · 1 description marker(s).

Identity · publisher landing page. Observed title · Homepage \| The DigiTrust Group - Managed Information Security Services.

4 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://www.digitrustgroup.com/agent-tesla-keylogger/>) · [Returned location](<https://www.digitrustgroup.com/>) · HTTP 200 · 2026-12-10T18:24:51.089599+00:00.
Edition SHA-256 · `1b0dd5c76043757d771229914e41946a92c8aebaf80b42b6990db1b6e8151fe9`.

<a id="relationship--ec134ae1-153b-46bb-b5f8-d1b9ac5275df"></a>
#### AppleSeed · S0622

`relationship--ec134ae1-153b-46bb-b5f8-d1b9ac5275df` @ 2026-04-29T14:23:06.246Z · catalog only.

Subject revision · `malware--295721d2-ee20-4fa3-ade3-37f4146b4570` @ 2025-04-25T14:42:53.967Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **Interface unspecified** (catalog). The object pulled by AppleSeed is a host timestamp. Collection supports access to a reading without identifying its representation.

**Malwarebytes Kimsuky June 2021** · unavailable. Jazi, H. (2021, June 1). Kimsuky APT continues to target South Korean government using AppleSeed backdoor. Retrieved June 10, 2021.

Citation `relationship--ec134ae1-153b-46bb-b5f8-d1b9ac5275df@2026-04-29T14:23:06.246Z/external_references/0` · 1 description marker(s).

Identity · redirect outside bibliography/publisher HTTPS scope. Observed title · —.

0 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://blog.malwarebytes.com/threat-analysis/2021/06/kimsuky-apt-continues-to-target-south-korean-government-using-appleseed-backdoor/>) · [Returned location](<https://www.malwarebytes.com/blog/threat-intelligence/2021/06/kimsuky-apt-continues-to-target-south-korean-government-using-appleseed-backdoor>) · HTTP 301 · 2026-12-10T18:24:51.089103+00:00.

<a id="relationship--7f6423c1-9b45-4265-a121-aae7a22b37d9"></a>
#### APT38 · G0082

`relationship--7f6423c1-9b45-4265-a121-aae7a22b37d9` @ 2026-09-30T20:05:48.708Z · report passage.

Subject revision · `intrusion-set--00f67a77-86a4-4adf-be26-1a54fc713340` @ 2026-10-09T03:56:03.463Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **Software-mediated read** (catalog and report). APT38 is described as running software that discovers the host time. The group-level example leaves the particular implementation unspecified.

**Microsoft Sapphire Sleet APR 2026** · passage supported. Microsoft Threat Intelligence. (2026, April 16). Dissecting Sapphire Sleet’s macOS intrusion from lure to compromise. Retrieved September 30, 2026.

Citation `relationship--7f6423c1-9b45-4265-a121-aae7a22b37d9@2026-09-30T20:05:48.708Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · Dissecting Sapphire Sleet’s macOS intrusion from lure to compromise \| Microsoft Security Blog.

261 parsed blocks · 2 topical · 2 selected for contextual review.
[Cited source](<https://www.microsoft.com/en-us/security/blog/2026/04/16/dissecting-sapphire-sleets-macos-intrusion-from-lure-to-compromise/>) · [Returned location](<https://www.microsoft.com/en-us/security/blog/2026/04/16/dissecting-sapphire-sleets-macos-intrusion-from-lure-to-compromise/>) · HTTP 200 · 2026-12-10T18:24:51.089681+00:00.
Edition SHA-256 · `0ade7ed0b73312a2ae799776b0e51e682dc830705ccae951905ff96f9998f530`.

**Source reports** · Microsoft describes malware associated with Sapphire Sleet collecting the host clock alongside other device fields.
MC warrant · supported · [T1124-clock](#T1124-clock) · elements m, Q. The pinned catalog lists Sapphire Sleet as an APT38 alias. The report scopes the behavior to the described malware.
Passage · /html[1]/body[1]/div[1]/main[1]/div[2]/div[2]/div[1]/div[1]/p[20] · normalized characters [0, 356) · `16df142557df66775d1aa832` · parser atlas-html-blocks/1 · block SHA-256 `efb26f46de677cd6590d28bef29e2a4c469184868c0d4708ef3d4c553d9c90f5`.

<a id="relationship--04d60222-e8da-4de5-bc58-dcfae65986f5"></a>
#### Astaroth · S0373

`relationship--04d60222-e8da-4de5-bc58-dcfae65986f5` @ 2026-04-29T14:23:05.910Z · catalog only.

Subject revision · `malware--edb24a93-1f7a-4bbf-a738-1397a14662c6` @ 2024-09-25T15:03:49.408Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **Interface unspecified** (catalog). Astaroth collects a timestamp from the infected machine. The catalog does not describe a recipient or a stored record.

**Cofense Astaroth Sept 2018** · no topic match in parsed blocks. Doaty, J., Garrett, P.. (2018, September 10). We’re Seeing a Resurgence of the Demonic Astaroth WMIC Trojan. Retrieved September 25, 2024.

Citation `relationship--04d60222-e8da-4de5-bc58-dcfae65986f5@2026-04-29T14:23:05.910Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · We’re Seeing a Resurgence of the Demonic Astaroth WMIC Trojan - Cofense.

91 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://web.archive.org/web/20200302071436/https://cofense.com/seeing-resurgence-demonic-astaroth-wmic-trojan/>) · [Returned location](<https://web.archive.org/web/20200302071436/https://cofense.com/seeing-resurgence-demonic-astaroth-wmic-trojan/>) · HTTP 200 · 2026-12-10T18:24:51.089835+00:00.
Edition SHA-256 · `123a332078189682d2098080e070a6dbf56a2c79ac3d8213271d67803100ac66`.

<a id="relationship--18787e29-05a1-49c5-9b8b-0376ba020bd7"></a>
#### AsyncRAT · S1087

`relationship--18787e29-05a1-49c5-9b8b-0376ba020bd7` @ 2026-04-29T14:23:05.938Z · report passage.

Subject revision · `tool--6a5947f3-1a36-4653-8734-526df3e1d28d` @ 2026-05-12T15:12:00.740Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-decision](#T1124-decision) · **Calendar-window comparison** (catalog and report). The system hour and weekday are checked against configured operating hours. The result is a schedule-match verdict.
- [T1124-clock](#T1124-clock) · **Calendar fields** (catalog). The checked inputs are the current hour and weekday, a subset of the calendar representation.

Catalog qualification · The check does not establish what happened after a particular verdict.

**ESET MirrorFace 2025** · passage supported.  Dominik Breitenbacher. (2025, March 18). Operation AkaiRyū: MirrorFace invites Europe to Expo 2025 and revives ANEL backdoor. Retrieved May 22, 2025.

Citation `relationship--18787e29-05a1-49c5-9b8b-0376ba020bd7@2026-04-29T14:23:05.938Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · Operation AkaiRyū: MirrorFace invites Europe to Expo 2025 and revives ANEL backdoor.

140 parsed blocks · 2 topical · 2 selected for contextual review.
[Cited source](<https://www.welivesecurity.com/en/eset-research/operation-akairyu-mirrorface-invites-europe-expo-2025-revives-anel-backdoor/>) · [Returned location](<https://www.eset.com/blog/en/research/operation-akairyu-mirrorface-invites-europe-expo-2025-revives-anel-backdoor/>) · HTTP 200 · 2026-12-10T18:24:51.089936+00:00.
Edition SHA-256 · `f896e313e855bd5dc4f17790b3f93b215187b5f27f3ec3b0e8582e7c8fb63ee8`.

**Source reports** · ESET says the analyzed AsyncRAT variant checks the current hour and weekday against its configured operating schedule.
MC warrant · supported · [T1124-decision](#T1124-decision) · elements P, m, Q. The configuration and available calendar fields are the named comparison inputs. An observed verdict on a particular host is unavailable.
Passage · /html[1]/body[1]/div[1]/div[1]/div[1]/div[1]/div[1]/div[2]/ul[2]/li[4] · normalized characters [0, 253) · `b5e2e93dccc034bd27280a11` · parser atlas-html-blocks/1 · block SHA-256 `e817f7aaca6ee056b75595545ad218debab679bd5f3c9b0f8699c436f2b4fe24`.

<a id="relationship--f2ce9aae-bb45-4018-a5f3-922b9fcdf26a"></a>
#### AvosLocker · S1053

`relationship--f2ce9aae-bb45-4018-a5f3-922b9fcdf26a` @ 2026-04-29T14:23:06.255Z · catalog only.

Subject revision · `malware--0945a1a5-a79a-47c8-9079-10c16cdfcb5d` @ 2025-04-21T19:40:47.538Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **Repeated sample** (catalog). AvosLocker checked the clock at two points surrounding an operation. Two readings are supported.

Alternatives · An interval measurement would additionally require evidence of subtraction or comparison.

**Malwarebytes AvosLocker Jul 2021** · unavailable. Hasherezade. (2021, July 23). AvosLocker enters the ransomware scene, asks for partners. Retrieved January 11, 2023.

Citation `relationship--f2ce9aae-bb45-4018-a5f3-922b9fcdf26a@2026-04-29T14:23:06.255Z/external_references/0` · 1 description marker(s).

Identity · redirect outside bibliography/publisher HTTPS scope. Observed title · —.

0 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://www.malwarebytes.com/blog/threat-intelligence/2021/07/avoslocker-enters-the-ransomware-scene-asks-for-partners>) · [Returned location](<https://www.malwarebytes.com/blog/threat-intelligence/2021/07/avoslocker-enters-the-ransomware-scene-asks-for-partners>) · HTTP 301 · 2026-12-10T18:24:51.091544+00:00.

<a id="relationship--9d30b96a-6518-449e-a665-3033dfcb44db"></a>
#### Azorult · S0344

`relationship--9d30b96a-6518-449e-a665-3033dfcb44db` @ 2026-04-29T14:23:06.139Z · report passage.

Subject revision · `malware--f9b05f33-d45d-4e4d-aafe-c208d38a0080` @ 2025-04-16T20:38:44.780Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-zone](#T1124-zone) · **Configuration read** (catalog and report). Azorult's subject matter is the host time zone. A zone setting does not supply the current instant.
- [T1124-clock](#T1124-clock) · **A separate AZORult analysis lists both local time and time zone among the host-profile fields the stealer collects.** (report). A separate AZORult analysis lists both local time and time zone among the host-profile fields the stealer collects.

**Unit42 Azorult Nov 2018** · passage supported. Yan, T., et al. (2018, November 21). New Wine in Old Bottle: New Azorult Variant Found in FindMyName Campaign using Fallout Exploit Kit. Retrieved November 29, 2018.

Citation `relationship--9d30b96a-6518-449e-a665-3033dfcb44db@2026-04-29T14:23:06.139Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · New Wine in Old Bottle: New Azorult Variant Found in FindMyName Campaign using Fallout Exploit Kit.

256 parsed blocks · 2 topical · 2 selected for contextual review.
[Cited source](<https://researchcenter.paloaltonetworks.com/2018/11/unit42-new-wine-old-bottle-new-azorult-variant-found-findmyname-campaign-using-fallout-exploit-kit/>) · [Returned location](<https://unit42.paloaltonetworks.com/unit42-new-wine-old-bottle-new-azorult-variant-found-findmyname-campaign-using-fallout-exploit-kit/>) · HTTP 200 · 2026-12-10T18:24:51.092848+00:00.
Edition SHA-256 · `0f3e0af4007e8f2bae7070949eaae888bf9e50d867de7bf242d9ece2e5cc8732`.

**Source reports** · The Azorult variant report includes time-zone information among the collected host attributes.
MC warrant · supported · [T1124-zone](#T1124-zone) · elements m, Q. The paragraph describes the variant in this campaign. No actual value is supplied.
Passage · /html[1]/body[1]/main[1]/section[2]/div[1]/div[1]/div[1]/div[1]/div[1]/p[89] · normalized characters [0, 257) · `9e2cac843d26744ed5cd2ae8` · parser atlas-html-blocks/1 · block SHA-256 `1399e28b870f537e223f77efe56a809a089479cafb13eb2e146fa8a373dfde88`.

**Proofpoint Azorult July 2018** · passage supported. Proofpoint. (2018, July 30). New version of AZORult stealer improves loading features, spreads alongside ransomware in new campaign. Retrieved November 29, 2018.

Citation `relationship--9d30b96a-6518-449e-a665-3033dfcb44db@2026-04-29T14:23:06.139Z/external_references/1` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · New version of AZORult stealer improves loading features, spreads alongside ransomware in new campaign \| Proofpoint US.

62 parsed blocks · 1 topical · 1 selected for contextual review.
[Cited source](<https://www.proofpoint.com/us/threat-insight/post/new-version-azorult-stealer-improves-loading-features-spreads-alongside>) · [Returned location](<https://www.proofpoint.com/us/threat-insight/post/new-version-azorult-stealer-improves-loading-features-spreads-alongside>) · HTTP 200 · 2026-12-10T18:24:51.093145+00:00.
Edition SHA-256 · `a3a866ea7ca9447e2ea79c86e9b45b3b3904cbea6481b7fab8c1b262ae81b34a`.

**Source reports** · A separate AZORult analysis lists both local time and time zone among the host-profile fields the stealer collects.
MC warrant · supported · [T1124-zone](#T1124-zone), [T1124-clock](#T1124-clock) · elements m, Q. This independent description concerns the profiled variant. Neither clock accuracy nor a device location follows.
Passage · /html[1]/body[1]/div[1]/main[1]/article[1]/div[3]/div[3]/ul[2]/li[4] · normalized characters [0, 327) · `148c484c192afb514882369a` · parser atlas-html-blocks/1 · block SHA-256 `f7c413c42511e4dce748b04802f8b203cdbfc280ad529969b950067eb4bf7d2d`.

<a id="relationship--39f8de6f-9df3-4e6b-9076-bd3464a2d5d2"></a>
#### BADHATCH · S1081

`relationship--39f8de6f-9df3-4e6b-9076-bd3464a2d5d2` @ 2026-04-29T14:23:05.999Z · report passage.

Subject revision · `malware--3553b49d-d4ae-4fb6-ab17-0adbc520c888` @ 2024-04-11T02:55:51.310Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **Date and time value** (catalog and report). BADHATCH names a date-time value in addition to uptime.
- [T1124-elapsed](#T1124-elapsed) · **Uptime value** (catalog and report). The second BADHATCH field is uptime, a duration measured relative to startup.

**BitDefender BADHATCH Mar 2021** · passage supported. Vrabie, V., et al. (2021, March 10). FIN8 Returns with Improved BADHATCH Toolkit. Retrieved September 8, 2021.

Citation `relationship--39f8de6f-9df3-4e6b-9076-bd3464a2d5d2@2026-04-29T14:23:05.999Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · WHITEPAPER Security FIN8 Returns with Improved BADHATCH Toolkit www.bitdefender.com.

104 parsed blocks · 2 topical · 2 selected for contextual review.
[Cited source](<https://www.bitdefender.com/files/News/CaseStudies/study/394/Bitdefender-PR-Whitepaper-BADHATCH-creat5237-en-EN.pdf>) · [Returned location](<https://www.bitdefender.com/files/News/CaseStudies/study/394/Bitdefender-PR-Whitepaper-BADHATCH-creat5237-en-EN.pdf>) · HTTP 200 · 2026-12-10T18:24:51.093991+00:00.
Edition SHA-256 · `8eba86aa9cf040c964b966aab9e7a965d4206046f2817bae2ca2bf74016fa0cf`.

**Source reports** · The BADHATCH toolkit report lists date-time and uptime as distinct outputs of its system-information function.
MC warrant · supported · [T1124-clock](#T1124-clock), [T1124-elapsed](#T1124-elapsed) · elements m, Q. The command table on page 5 follows the BADHATCH shell description on page 4. It specifies outputs rather than one observed run.
Passage · page 5, paragraph 3 · normalized characters [0, 584) · `79dd14f9db5a6895a06df090` · parser atlas-pdf-native/1 · block SHA-256 `db34ae5d1d2a28c1309f4a7105694098fc8cd535b4c268635b971396994374ec`.

<a id="relationship--6d9f427b-f016-4100-a30a-c13648536e81"></a>
#### Bazar · S0534

`relationship--6d9f427b-f016-4100-a30a-c13648536e81` @ 2026-04-29T14:23:06.074Z · catalog only.

Subject revision · `malware--99fdf3b4-96ef-4ab9-b191-fc683441cad0` @ 2023-12-04T19:42:13.073Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **Interface unspecified** (catalog). Bazar's capability is described as collecting host time without identifying the field format or caller.

**Cybereason Bazar July 2020** · wrong document. Cybereason Nocturnus. (2020, July 16). A BAZAR OF TRICKS: FOLLOWING TEAM9’S DEVELOPMENT CYCLES. Retrieved November 18, 2020.

Citation `relationship--6d9f427b-f016-4100-a30a-c13648536e81@2026-04-29T14:23:06.074Z/external_references/0` · 1 description marker(s).

Identity · publisher landing page. Observed title · Secure What's Next \| LevelBlue.

50 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://www.cybereason.com/blog/a-bazar-of-tricks-following-team9s-development-cycles>) · [Returned location](<https://www.levelblue.com/>) · HTTP 200 · 2026-12-10T18:24:51.099157+00:00.
Edition SHA-256 · `00a8abb7ea26037c4bd6f8527b516cb051451faceb812a76dfc36673e26d9676`.

**NCC Group Team9 June 2020** · unavailable. Pantazopoulos, N. (2020, June 2). In-depth analysis of the new Team9 malware family. Retrieved December 1, 2020.

Citation `relationship--6d9f427b-f016-4100-a30a-c13648536e81@2026-04-29T14:23:06.074Z/external_references/1` · 1 description marker(s).

Identity · redirect outside bibliography/publisher HTTPS scope. Observed title · —.

0 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://research.nccgroup.com/2020/06/02/in-depth-analysis-of-the-new-team9-malware-family/>) · [Returned location](<https://research.nccgroup.com/2020/06/02/in-depth-analysis-of-the-new-team9-malware-family/>) · HTTP 307 · 2026-12-10T18:24:51.100741+00:00.

<a id="relationship--73fdccb0-fbf6-4d38-b935-65bb00fd193a"></a>
#### BeaverTail · S1246

`relationship--73fdccb0-fbf6-4d38-b935-65bb00fd193a` @ 2026-04-29T14:23:06.084Z · report passage.

Subject revision · `malware--6055aee2-d1c6-4877-94e9-a3bde9936470` @ 2025-10-24T00:40:04.709Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **Host timestamp** (catalog). ATT&amp;CK attributes obtaining the device timestamp to BeaverTail. The primary passage describes the value alongside outgoing data.
- [T1124-transfer](#T1124-transfer) · **Time carried with data** (catalog and report). The catalog separately describes sending the timestamp. The cited ESET passage supports its inclusion in the upload.

Catalog qualification · The report does not identify the clock source or prove successful receipt.

**ESET Contagious Interview BeaverTail InvisibleFerret February 2025** · passage supported. Matej Havranek. (2025, February 20). DeceptiveDevelopment targets freelance developers. Retrieved October 17, 2025.

Citation `relationship--73fdccb0-fbf6-4d38-b935-65bb00fd193a@2026-04-29T14:23:06.084Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · DeceptiveDevelopment targets freelance developers.

186 parsed blocks · 2 topical · 2 selected for contextual review.
[Cited source](<https://www.welivesecurity.com/en/eset-research/deceptivedevelopment-targets-freelance-developers/>) · [Returned location](<https://www.eset.com/blog/en/research/deceptivedevelopment-targets-freelance-developers/>) · HTTP 200 · 2026-12-10T18:24:51.100922+00:00.
Edition SHA-256 · `b2b7fc86331750b3db895c2fa9579695fab54f8bbd551e23b959e3ca693ece91`.

**Scope challenge** · The article's ATT&amp;CK summary attributes a system-time collection item to InvisibleFerret. The separate BeaverTail paragraph supports a timestamp in uploaded data and leaves its clock source unstated.

**Source reports** · ESET says a current timestamp accompanies data uploaded by BeaverTail.
MC warrant · supported · [T1124-transfer](#T1124-transfer) · elements m, Q. The paragraph establishes the outbound field. Its origin, clock interface and successful delivery remain unknown.
Passage · /html[1]/body[1]/div[1]/div[1]/div[1]/div[1]/div[1]/div[2]/p[36] · normalized characters [0, 479) · `302b702eabbe1437bf2340e9` · parser atlas-html-blocks/1 · block SHA-256 `8b5955c497f48e9fc28de403a20deb166cb6a0d6f81c0b210923e327431780ce`.

<a id="relationship--c8a023b1-b472-40fc-98be-5709180e2628"></a>
#### BendyBear · S0574

`relationship--c8a023b1-b472-40fc-98be-5709180e2628` @ 2026-04-29T14:23:06.199Z · report passage.

Subject revision · `malware--805480f1-6caa-4a67-8ca9-b2b39650d986` @ 2024-04-11T02:54:10.246Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **Local time** (catalog and report). BendyBear is described as able to determine the local time. The catalog gives no generated artifact or comparison.
- [T1124-derived](#T1124-derived) · **Unit 42 reports that the BendyBear code uses current host time as an input to generating another value.** (report). Unit 42 reports that the BendyBear code uses current host time as an input to generating another value.

**Unit42 BendyBear Feb 2021** · passage supported. Harbison, M. (2021, February 9). BendyBear: Novel Chinese Shellcode Linked With Cyber Espionage Group BlackTech. Retrieved February 16, 2021.

Citation `relationship--c8a023b1-b472-40fc-98be-5709180e2628@2026-04-29T14:23:06.199Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · BendyBear: Novel Chinese Shellcode Linked With Cyber Espionage Group BlackTech.

251 parsed blocks · 1 topical · 1 selected for contextual review.
[Cited source](<https://unit42.paloaltonetworks.com/bendybear-shellcode-blacktech/>) · [Returned location](<https://unit42.paloaltonetworks.com/bendybear-shellcode-blacktech/>) · HTTP 200 · 2026-12-10T18:24:51.104206+00:00.
Edition SHA-256 · `f6e661aa869c812f68a156d927d46a498abbe36db22b3cc835a3d759d4611b1f`.

**Source reports** · Unit 42 reports that the BendyBear code uses current host time as an input to generating another value.
MC warrant · supported · [T1124-clock](#T1124-clock), [T1124-derived](#T1124-derived) · elements m. The host clock is an input. Direct exposure of the original reading to an operator is unreported.
Passage · /html[1]/body[1]/main[1]/section[2]/div[1]/div[1]/div[1]/div[1]/div[1]/p[7] · normalized characters [99, 729) · `4af65826e90c846270f61fff` · parser atlas-html-blocks/1 · block SHA-256 `de62e985bb596626a3ae0f677680d87da8f54ad5221a5c5d10f53d0eb3fe419f`.

<a id="relationship--7e2d9f42-18be-4b95-9300-db7d6afa50ec"></a>
#### BISCUIT · S0017

`relationship--7e2d9f42-18be-4b95-9300-db7d6afa50ec` @ 2026-04-29T14:23:06.098Z · catalog only.

Subject revision · `malware--b8eb28e4-48a6-40ae-951a-328714f75eda` @ 2023-12-26T19:55:54.853Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-elapsed](#T1124-elapsed) · **Software-provided field** (catalog). BISCUIT exposes an uptime field. Its value is elapsed time since startup, distinct from a calendar timestamp.

**Mandiant APT1** · identity open. Mandiant. (n.d.). APT1 Exposing One of China’s Cyber Espionage Units. Retrieved July 18, 2016.

Citation `relationship--7e2d9f42-18be-4b95-9300-db7d6afa50ec@2026-04-29T14:23:06.098Z/external_references/0` · 1 description marker(s).

Identity · observed title differs from bibliography. Observed title · Mandiant Cybersecurity Consulting \| Google Cloud.

847 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://www.fireeye.com/content/dam/fireeye-www/services/pdfs/mandiant-apt1-report.pdf>) · [Returned location](<https://cloud.google.com/security/mandiant>) · HTTP 200 · 2026-12-10T18:24:51.106950+00:00.
Edition SHA-256 · `b21654f39d1111f329f252d739cada934654df0f41187e3c840e0aa2cb3c98fd`.

<a id="relationship--e7622538-5858-4804-960e-e9ef427a1a43"></a>
#### Bisonal · S0268

`relationship--e7622538-5858-4804-960e-e9ef427a1a43` @ 2026-04-29T14:23:06.240Z · catalog only.

Subject revision · `malware--65ffc206-d7c1-45b3-b543-f6b726e7840d` @ 2024-04-11T02:53:35.918Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **Local time** (catalog). Bisonal checks the time set on the infected machine. The row contains no test criterion for a separate verdict.

**Kaspersky CactusPete Aug 2020** · no topic match in parsed blocks. Zykov, K. (2020, August 13). CactusPete APT group’s updated Bisonal backdoor. Retrieved May 5, 2021.

Citation `relationship--e7622538-5858-4804-960e-e9ef427a1a43@2026-04-29T14:23:06.240Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · CactusPete APT group’s updated Bisonal backdoor \| Securelist.

128 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://securelist.com/cactuspete-apt-groups-updated-bisonal-backdoor/97962/>) · [Returned location](<https://securelist.com/cactuspete-apt-groups-updated-bisonal-backdoor/97962/>) · HTTP 200 · 2026-12-10T18:24:51.105839+00:00.
Edition SHA-256 · `36f3d85ffdccdb4a251e5b770f5e031aa2743b47da401a009b35f04b79e1eef9`.

<a id="relationship--d1d27a0f-ae6d-4058-b0ad-581aaf939e4a"></a>
#### BLUELIGHT · S0657

`relationship--d1d27a0f-ae6d-4058-b0ad-581aaf939e4a` @ 2026-04-29T14:23:06.212Z · report passage.

Subject revision · `malware--8bd47506-29ae-44ea-a5c1-c57e8a1ab6b0` @ 2024-04-11T02:49:24.851Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **Local time** (catalog). BLUELIGHT's stated capability concerns local time on the host, without an account of its eventual use.
- [T1124-artifact](#T1124-artifact) · **The BLUELIGHT analysis describes screenshots given filenames that encode a timestamp.** (report). The BLUELIGHT analysis describes screenshots given filenames that encode a timestamp.

**Volexity InkySquid BLUELIGHT August 2021** · passage supported. Cash, D., Grunzweig, J., Meltzer, M., Adair, S., Lancaster, T. (2021, August 17). North Korean APT InkySquid Infects Victims Using Browser Exploits. Retrieved September 30, 2021.

Citation `relationship--d1d27a0f-ae6d-4058-b0ad-581aaf939e4a@2026-04-29T14:23:06.212Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · North Korean APT InkySquid Infects Victims Using Browser Exploits \| Volexity.

93 parsed blocks · 1 topical · 1 selected for contextual review.
[Cited source](<https://www.volexity.com/blog/2021/08/17/north-korean-apt-inkysquid-infects-victims-using-browser-exploits/>) · [Returned location](<https://www.volexity.com/blog/2021/08/17/north-korean-apt-inkysquid-infects-victims-using-browser-exploits/>) · HTTP 200 · 2026-12-10T18:24:51.107423+00:00.
Edition SHA-256 · `0b87df8b2ec61b7bb808b295aa4f3cfb1a61d53e1fa7d01534347207b368935b`.

**Source reports** · The BLUELIGHT analysis describes screenshots given filenames that encode a timestamp.
MC warrant · supported · [T1124-artifact](#T1124-artifact) · elements m, Q. The named artifact is explicit. Whether that timestamp comes from the local clock requires additional evidence.
Passage · /html[1]/body[1]/main[1]/div[1]/section[1]/div[1]/div[1]/p[33] · normalized characters [57, 371) · `364fb3af857cc00ea8abe4ba` · parser atlas-html-blocks/1 · block SHA-256 `afc409c17b32b341fadb46ee6b9aa46edc445fb4362eb3ec163e336e4b2e6c04`.

<a id="relationship--6c053469-7bd4-4b55-90b2-289a09aa53fa"></a>
#### BRONZE BUTLER · G0060

`relationship--6c053469-7bd4-4b55-90b2-289a09aa53fa` @ 2026-07-31T18:48:10.559Z · report passage.

Subject revision · `intrusion-set--93f52415-0fe4-4d3d-896c-fc9b8e88ab90` @ 2026-07-31T18:48:09.344Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **System utility** (catalog and report). BRONZE BUTLER used a system utility to check the target's local time. The tool provides a route to a clock reading.

**Secureworks BRONZE BUTLER Oct 2017** · passage supported. Counter Threat Unit Research Team. (2017, October 12). BRONZE BUTLER Targets Japanese Enterprises. Retrieved January 4, 2018.

Citation `relationship--6c053469-7bd4-4b55-90b2-289a09aa53fa@2026-07-31T18:48:10.559Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · BRONZE BUTLER Hacker Group Targets Japanese Enterprises.

236 parsed blocks · 1 topical · 1 selected for contextual review.
[Cited source](<https://www.secureworks.com/research/bronze-butler-targets-japanese-businesses>) · [Returned location](<https://www.sophos.com/en-us/research/bronze-butler-targets-japanese-businesses>) · HTTP 200 · 2026-12-10T18:24:51.386281+00:00.
Edition SHA-256 · `ef43549ec97f3f034efd0e38a09846e5be77fa132b96a3da255e28461b821590`.

**Source reports** · The BRONZE BUTLER report describes a utility used to check local time on a target.
MC warrant · supported · [T1124-clock](#T1124-clock) · elements m. This is a described procedure. It supplies no particular returned time.
Passage · /html[1]/body[1]/main[1]/div[1]/section[3]/div[1]/div[1]/div[1]/div[2]/div[1]/div[1]/ol[1]/li[2] · normalized characters [0, 72) · `4ea63f0716732da7b82fb201` · parser atlas-html-blocks/1 · block SHA-256 `ca887e2a02d4edee3daa2c5c9c83383822f53e32813d6cb610f7e79e80245997`.

<a id="relationship--56465210-d279-4982-a9fa-94a69f5b0b80"></a>
#### build_downer · S0471

`relationship--56465210-d279-4982-a9fa-94a69f5b0b80` @ 2026-04-29T14:23:06.043Z · report passage.

Subject revision · `malware--d2c7f8ad-3b50-4cfa-bbb1-799eff06fb40` @ 2025-04-25T14:44:46.558Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **Local time** (catalog and report). Determining local time provides the input described in the build_downer example.
- [T1124-decision](#T1124-decision) · **Calendar-window comparison** (catalog and report). The installation window is limited to hours of activity. The distinct decision depends on a time window as well as the reading.

Catalog qualification · The relationship gives no measurements defining an individual device's active hours.

**Trend Micro Tick November 2019** · passage supported. Chen, J. et al. (2019, November). Operation ENDTRADE: TICK’s Multi-Stage Backdoors for Attacking Industries and Stealing Classified Data. Retrieved June 9, 2020.

Citation `relationship--56465210-d279-4982-a9fa-94a69f5b0b80@2026-04-29T14:23:06.043Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · Operation ENDTRADE: TICK’s Multi-Stage Backdoors for Attacking Industries and Stealing Classified Data By Joey Chen, Hiroyuki Kakara, and Masaoki Shoji.

306 parsed blocks · 2 topical · 2 selected for contextual review.
[Cited source](<https://documents.trendmicro.com/assets/pdf/Operation-ENDTRADE-TICK-s-Multi-Stage-Backdoors-for-Attacking-Industries-and-Stealing-Classified-Data.pdf>) · [Returned location](<https://documents.trendmicro.com/assets/pdf/Operation-ENDTRADE-TICK-s-Multi-Stage-Backdoors-for-Attacking-Industries-and-Stealing-Classified-Data.pdf>) · HTTP 200 · 2026-12-10T18:24:51.619639+00:00.
Edition SHA-256 · `566cfafc4cbde977f29242e4aedd3557fc67784d12e1b703719ec40d56369d43`.

**Source reports** · The build_downer section describes checking local time and limiting installation to a period of host activity.
MC warrant · supported · [T1124-clock](#T1124-clock), [T1124-decision](#T1124-decision) · elements m, Q. The software name is established in the section on the preceding PDF page. Successful installation on any given host is unknown.
Passage · page 21, paragraph 2 · normalized characters [0, 149) · `16eb5efa0c0faf68681da6ce` · parser atlas-pdf-native/1 · block SHA-256 `465d26fe67cbe2ec6db13feb4d67cac74e18967f872e140fc5fe46c1dec7bc10`.

<a id="relationship--c5e582d2-aea4-4828-8b9c-5bfe1ca72504"></a>
#### C0015 · C0015

`relationship--c5e582d2-aea4-4828-8b9c-5bfe1ca72504` @ 2026-07-31T18:47:25.636Z · catalog only.

Subject revision · `campaign--78068e68-4124-4243-b6f4-76e4e5be8a06` @ 2026-07-31T18:47:24.571Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-remote](#T1124-remote) · **Network time query** (catalog). C0015's collection is described at network scope. A network-derived reading is the stated target.

Catalog qualification · The particular responding host and its clock reference are unspecified.

**DFIR Conti Bazar Nov 2021** · no topic match in parsed blocks. DFIR Report. (2021, November 29). CONTInuing the Bazar Ransomware Story. Retrieved September 29, 2022.

Citation `relationship--c5e582d2-aea4-4828-8b9c-5bfe1ca72504@2026-07-31T18:47:25.636Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · CONTInuing the Bazar Ransomware Story.

7 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://thedfirreport.com/2021/11/29/continuing-the-bazar-ransomware-story/>) · [Returned location](<https://thedfirreport.com/2021/11/29/continuing-the-bazar-ransomware-story/>) · HTTP 200 · 2026-12-10T18:24:51.680414+00:00.
Edition SHA-256 · `fee483659e6b24250e70ff38b4f8206d049bfbd850825043a614d5243c86c6e2`.

<a id="relationship--290c5e81-69e8-4ca1-983e-b24e675e7f89"></a>
#### CanisterWorm · S9042

`relationship--290c5e81-69e8-4ca1-983e-b24e675e7f89` @ 2026-07-27T18:41:54.504Z · report passage.

Subject revision · `malware--5b30f717-1d7b-4e91-a97d-be361d00aa5e` @ 2026-07-31T02:39:34.113Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-decision](#T1124-decision) · **Zone-membership comparison** (catalog and report). CanisterWorm checks whether the configured zone matches a named set. That comparison yields a match result.

Alternatives · Reading the full zone value would be another placement if the implementation exposes it separately.

**Aikido CanisterWorm MAR 2026** · passage supported. Eriksen, C. (2026, March 22). CanisterWorm Gets Teeth: TeamPCP's Kubernetes Wiper Targets Iran. Retrieved July 27, 2026.

Citation `relationship--290c5e81-69e8-4ca1-983e-b24e675e7f89@2026-07-27T18:41:54.504Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · CanisterWorm Gets Teeth: TeamPCP's Kubernetes Wiper Targets Iran.

94 parsed blocks · 3 topical · 3 selected for contextual review.
[Cited source](<https://www.aikido.dev/blog/teampcp-stage-payload-canisterworm-iran>) · [Returned location](<https://www.aikido.dev/blog/teampcp-stage-payload-canisterworm-iran>) · HTTP 200 · 2026-12-10T18:24:51.693196+00:00.
Edition SHA-256 · `2f5a387fdcbf0fc24d3c9b71fbbb9d6e4c08bc93d91a18c29f05fcdec5d57630`.

**Source reports** · The CanisterWorm report describes different behavior depending on whether zone or locale configuration indicates a target region.
MC warrant · supported · [T1124-decision](#T1124-decision) · elements m, Q. This is evidence for the comparison. It does not establish the host's actual location.
Passage · /html[1]/body[1]/div[1]/main[1]/div[2]/section[1]/div[2]/div[1]/div[1]/div[1]/div[1]/div[1]/div[1]/div[3]/p[10] · normalized characters [0, 151) · `7f0fdc32fa040d3a25d638dd` · parser atlas-html-blocks/1 · block SHA-256 `2529b74c20676a15853e385adaa5e3abb2f3b583fe7de304509afb00ba634e54`.

**Palo Alto TeamPCP MAR 2026** · no topic match in parsed blocks. Unit 42. (2026, March 31). Weaponizing the Protectors: TeamPCP’s Multi-Stage Supply Chain Attack on Security Infrastructure. Retrieved July 1, 2026.

Citation `relationship--290c5e81-69e8-4ca1-983e-b24e675e7f89@2026-07-27T18:41:54.504Z/external_references/1` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · Weaponizing the Protectors: TeamPCP’s Multi-Stage Supply Chain Attack on Security Infrastructure.

263 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://unit42.paloaltonetworks.com/teampcp-supply-chain-attacks/>) · [Returned location](<https://unit42.paloaltonetworks.com/teampcp-supply-chain-attacks/>) · HTTP 200 · 2026-12-10T18:24:51.816739+00:00.
Edition SHA-256 · `b09aab8f89daac706159ff4b4eba5eff53dee4b25a5066d8b469c50a4a35dc5c`.

<a id="relationship--a3d44c1d-2833-4355-b560-2a7a4fcaac14"></a>
#### Cannon · S0351

`relationship--a3d44c1d-2833-4355-b560-2a7a4fcaac14` @ 2026-04-29T14:23:06.148Z · report passage.

Subject revision · `malware--d20b397a-ea47-48a9-b503-2e2a3551e11d` @ 2025-04-25T14:44:46.016Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-zone](#T1124-zone) · **Configuration read** (catalog and report). Cannon can collect the host's current zone. The object is a configuration value rather than a clock reading.

**Unit42 Cannon Nov 2018** · passage supported. Falcone, R., Lee, B. (2018, November 20). Sofacy Continues Global Attacks and Wheels Out New ‘Cannon’ Trojan. Retrieved November 26, 2018.

Citation `relationship--a3d44c1d-2833-4355-b560-2a7a4fcaac14@2026-04-29T14:23:06.148Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · Sofacy Continues Global Attacks and Wheels Out New ‘Cannon’ Trojan.

175 parsed blocks · 1 topical · 1 selected for contextual review.
[Cited source](<https://researchcenter.paloaltonetworks.com/2018/11/unit42-sofacy-continues-global-attacks-wheels-new-cannon-trojan/>) · [Returned location](<https://unit42.paloaltonetworks.com/unit42-sofacy-continues-global-attacks-wheels-new-cannon-trojan/>) · HTTP 200 · 2026-12-10T18:24:52.070101+00:00.
Edition SHA-256 · `876f1a624c68eb37262caef568b26122156f14e6949db4574f4a6ee15fc2ecce`.

**Source reports** · The Cannon report lists the standard name of the current time zone as a collected information field.
MC warrant · partial · [T1124-zone](#T1124-zone) · elements Q. The preceding appendix paragraph introduces the list. The field name does not establish a particular zone value.
Passage · /html[1]/body[1]/main[1]/section[2]/div[1]/div[1]/div[1]/div[1]/div[1]/ul[3]/li[7] · normalized characters [0, 37) · `bb7f3683bd9c693692f46f47` · parser atlas-html-blocks/1 · block SHA-256 `b1e3fd5c5c3f36ba21d68e5bfdb5e2f0e1c728ff301fa7fee83769b5f89c8044`.

<a id="relationship--40a2c8e2-df1c-41a8-beec-951214c8e101"></a>
#### Carbon · S0335

`relationship--40a2c8e2-df1c-41a8-beec-951214c8e101` @ 2026-04-29T14:23:06.013Z · catalog only.

Subject revision · `malware--b7e9880a-7a7c-4162-bddb-e28e8ef2bf1f` @ 2025-04-25T14:44:30.048Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **System utility** (catalog). Carbon uses a system command to get time information. The description limits the claimed result to system time.

**GovCERT Carbon May 2016** · attribution or scope challenged. GovCERT. (2016, May 23). Technical Report about the Espionage Case at RUAG. Retrieved November 7, 2018.

Citation `relationship--40a2c8e2-df1c-41a8-beec-951214c8e101@2026-04-29T14:23:06.013Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · MELANI:GovCERT TLP WHITE APT Case RUAG Technical Report Author: GovCERT.ch Date: 23rd May 2016 TLP: WHITE Topic: Technical Report about the Espionage Case at RUAG.

222 parsed blocks · 2 topical · 2 selected for contextual review.
[Cited source](<https://web.archive.org/web/20170718174931/https://www.melani.admin.ch/dam/melani/de/dokumente/2016/technical%20report%20ruag.pdf.download.pdf/Report_Ruag-Espionage-Case.pdf>) · [Returned location](<https://web.archive.org/web/20170718174931/https://www.melani.admin.ch/dam/melani/de/dokumente/2016/technical%20report%20ruag.pdf.download.pdf/Report_Ruag-Espionage-Case.pdf>) · HTTP 200 · 2026-12-10T18:24:52.070232+00:00.
Edition SHA-256 · `849ab619d1efed5ea26a375964ad225a245fa468201c8a3c30bdcaa6b7f336fe`.

**Scope challenge** · The recovered paragraph describes an initial profiling script. Although the same report discusses Carbon elsewhere, this passage does not bind that script's date-time collection to Carbon.

<a id="relationship--3881653b-bd16-4eba-ab35-81da1872c5c8"></a>
#### ccf32 · S1043

`relationship--3881653b-bd16-4eba-ab35-81da1872c5c8` @ 2026-04-29T14:23:05.997Z · report passage.

Subject revision · `malware--a394448a-4576-41b8-81cc-9b61abad94ab` @ 2025-04-16T20:38:28.343Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **Local time** (catalog and report). ccf32 determines local time on targeted machines. No other time reference or destination is described.
- [T1124-artifact](#T1124-artifact) · **The researchers say ccf32 names a temporary directory using the calendar date derived from local time.** (report). The researchers say ccf32 names a temporary directory using the calendar date derived from local time.

**Bitdefender FunnyDream Campaign November 2020** · passage supported. Vrabie, V. (2020, November). Dissecting a Chinese APT Targeting South Eastern Asian Government Institutions. Retrieved September 19, 2022.

Citation `relationship--3881653b-bd16-4eba-ab35-81da1872c5c8@2026-04-29T14:23:05.997Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · WHITEPAPER web use only Dissecting a Chinese APT Targeting South Eastern Asian Government Institutions www.bitdefender.com.

257 parsed blocks · 5 topical · 4 selected for contextual review.
[Cited source](<https://www.bitdefender.com/files/News/CaseStudies/study/379/Bitdefender-Whitepaper-Chinese-APT.pdf>) · [Returned location](<https://www.bitdefender.com/files/News/CaseStudies/study/379/Bitdefender-Whitepaper-Chinese-APT.pdf>) · HTTP 200 · 2026-12-10T18:24:52.076062+00:00.
Edition SHA-256 · `9ec7501e85bb0279cefaf4654359f0d0c6c71e72b0ff1de056d7ad7e3ae0e38e`.

**Source reports** · The researchers say ccf32 names a temporary directory using the calendar date derived from local time.
MC warrant · supported · [T1124-clock](#T1124-clock), [T1124-artifact](#T1124-artifact) · elements m, Q. This establishes date components in a directory name. An absolute timestamp or destination for the data is unreported.
Passage · page 10, paragraph 9 · normalized characters [0, 246) · `5e6a2b58d09281e035f9503b` · parser atlas-pdf-native/1 · block SHA-256 `8bb630ad7d8f8aa1c6768b2597758cfc5ef59dea084b5ef224662808d5b08a90`.

<a id="relationship--9736ff6e-3b76-47be-a523-3be6076ce5eb"></a>
#### Chimera · G0114

`relationship--9736ff6e-3b76-47be-a523-3be6076ce5eb` @ 2026-07-31T20:48:41.454Z · report passage.

Subject revision · `intrusion-set--8c1f0187-0826-4320-bddc-5f326cfcfe2c` @ 2026-07-31T20:48:40.932Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **System utility** (catalog and report). Chimera used two command forms for system time discovery. They support a shared retrieval purpose.
- [T1124-remote](#T1124-remote) · **A separate observed-command entry identifies a time query directed at another host.** (report). A separate observed-command entry identifies a time query directed at another host.

Catalog qualification · The description leaves their time authority, returned precision and site of observation open.

**NCC Group Chimera January 2021** · passage supported. Jansen, W . (2021, January 12). Abusing cloud services to fly under the radar. Retrieved September 12, 2024.

Citation `relationship--9736ff6e-3b76-47be-a523-3be6076ce5eb@2026-07-31T20:48:41.454Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · Abusing cloud services to fly under the radar – NCC Group Research.

354 parsed blocks · 4 topical · 4 selected for contextual review.
[Cited source](<https://web.archive.org/web/20230218064220/https://research.nccgroup.com/2021/01/12/abusing-cloud-services-to-fly-under-the-radar/>) · [Returned location](<https://web.archive.org/web/20230218064220/https://research.nccgroup.com/2021/01/12/abusing-cloud-services-to-fly-under-the-radar/>) · HTTP 200 · 2026-12-10T18:24:52.078018+00:00.
Edition SHA-256 · `ec9b50fea34436cb84374883b1b9ea1851a2d5310ef22ac0efaddc074f1060a0`.

**Source reports** · The report's observed-command appendix identifies a local-time display operation under system-time discovery.
MC warrant · partial · [T1124-clock](#T1124-clock) · elements m. The appendix supports the named operation. Neither a returned reading nor its authority is shown.
Passage · /html[1]/body[1]/div[1]/div[2]/div[1]/div[1]/main[1]/article[1]/div[2]/figure[5]/table[1]/tbody[1]/tr[45] · normalized characters [0, 31) · `f8897db514153ce5995a4fe9` · parser atlas-html-blocks/1 · block SHA-256 `bd477dec7594979839f2870ac3e7cac828c70f3a5991d3d2c3fdbf9ee52c93e3`.

**Source reports** · A separate observed-command entry identifies a time query directed at another host.
MC warrant · partial · [T1124-remote](#T1124-remote) · elements m. The target operand supports a remote request. The passage provides no response or completed synchronization.
Passage · /html[1]/body[1]/div[1]/div[2]/div[1]/div[1]/main[1]/article[1]/div[2]/figure[5]/table[1]/tbody[1]/tr[46] · normalized characters [0, 48) · `95cf36825e55f370a78393c9` · parser atlas-html-blocks/1 · block SHA-256 `2d47a4ac6abdccd061139b89f5eee56425188faeec40d6c079f5dcf628e1c7c3`.

<a id="relationship--b6f54741-1424-4a3c-b83e-1c94df063186"></a>
#### Clambling · S0660

`relationship--b6f54741-1424-4a3c-b83e-1c94df063186` @ 2026-04-29T14:23:06.175Z · report passage.

Subject revision · `malware--6e95feb1-78ee-48d3-b421-4d76663b5c49` @ 2025-04-25T14:43:43.008Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **Interface unspecified** (catalog and report). Clambling can determine the current time. The wording specifies the result but leaves the retrieval route unstated.
- [T1124-transfer](#T1124-transfer) · **The report lists current time among the information its type 1 backdoor sends about the host.** (report). The report lists current time among the information its type 1 backdoor sends about the host.

**Trend Micro DRBControl February 2020** · passage supported. Lunghi, D. et al. (2020, February). Uncovering DRBControl. Retrieved November 12, 2021.

Citation `relationship--b6f54741-1424-4a3c-b83e-1c94df063186@2026-04-29T14:23:06.175Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · Uncovering DRBControl Inside the Cyberespionage Campaign Targeting Gambling Operations Daniel Lunghi, Cedric Pernet, Kenney Lu, and Jamz Yaneza.

510 parsed blocks · 5 topical · 4 selected for contextual review.
[Cited source](<https://documents.trendmicro.com/assets/white_papers/wp-uncovering-DRBcontrol.pdf>) · [Returned location](<https://documents.trendmicro.com/assets/white_papers/wp-uncovering-DRBcontrol.pdf>) · HTTP 200 · 2026-12-10T18:24:52.132068+00:00.
Edition SHA-256 · `81312ff2153a3f6ca2ebf723f253af2a97bf0682a3ced81d3138ef835cc94e34`.

**Source reports** · The report lists current time among the information its type 1 backdoor sends about the host.
MC warrant · partial · [T1124-clock](#T1124-clock), [T1124-transfer](#T1124-transfer) · elements Q. The Clambling attribution relies on the report's surrounding type 1 backdoor analysis and detection names. The passage does not identify the clock interface.
Passage · page 10, paragraph 16 · normalized characters [0, 14) · `c515b3fe9bec1affdb7487e0` · parser atlas-pdf-native/1 · block SHA-256 `f2c13c0760d072f6e27d306fdd3fc93bbac60ac2895c91d83ed2b384d9ab652f`.

<a id="relationship--c7c1411a-42c8-4d7e-9b56-0465370759de"></a>
#### ComRAT · S0126

`relationship--c7c1411a-42c8-4d7e-9b56-0465370759de` @ 2026-04-29T14:23:06.198Z · catalog only.

Subject revision · `malware--da5880b4-f7da-4869-85f2-e0aba84b8565` @ 2025-04-16T20:38:37.924Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **Calendar fields** (catalog). ComRAT checks the victim system's date and time.
- [T1124-decision](#T1124-decision) · **Calendar-window comparison** (catalog). The relationship connects the calendar check to a business-hours condition. The condition adds a schedule requirement.

**CISA ComRAT Oct 2020** · identity open. CISA. (2020, October 29). Malware Analysis Report (AR20-303A). Retrieved December 9, 2020.

Citation `relationship--c7c1411a-42c8-4d7e-9b56-0465370759de@2026-04-29T14:23:06.198Z/external_references/0` · 1 description marker(s).

Identity · observed title differs from bibliography. Observed title · MAR-10310246-2.v1 – PowerShell Script: ComRAT \| CISA.

8 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://us-cert.cisa.gov/ncas/analysis-reports/ar20-303a>) · [Returned location](<https://www.cisa.gov/news-events/analysis-reports/ar20-303a>) · HTTP 200 · 2026-12-10T18:24:52.203575+00:00.
Edition SHA-256 · `79133513a6b9faaed61ce81375275e9fb7941193cead3712eb6465287e6ae5e6`.

<a id="relationship--3074f3bd-5a30-4ad2-9a2c-45b1573a454e"></a>
#### Conficker · S0608

`relationship--3074f3bd-5a30-4ad2-9a2c-45b1573a454e` @ 2026-04-29T14:23:05.977Z · report passage.

Subject revision · `malware--58eddbaf-7416-419a-ad7b-e65b9d4c3b55` @ 2025-04-16T20:38:10.239Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **UTC calendar field** (catalog and report). Conficker's reported input is the current UTC date on the victim system.
- [T1124-remote](#T1124-remote) · **External date reference** (catalog and report). The row also says it contacts time servers for a current date, requiring an external reference.
- [T1124-derived](#T1124-derived) · **Calendar input to generated name** (catalog and report). The date is used in name generation. This supports a value with a date dependency, separate from the initial lookup.

Catalog qualification · Which source supplied an individual generated value is unresolved.

**SANS Conficker** · passage supported. Burton, K. (n.d.). The Conficker Worm. Retrieved February 18, 2021.

Citation `relationship--3074f3bd-5a30-4ad2-9a2c-45b1573a454e@2026-04-29T14:23:05.977Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · SANS Institute.

53 parsed blocks · 1 topical · 1 selected for contextual review.
[Cited source](<https://web.archive.org/web/20200125132645/https://www.sans.org/security-resources/malwarefaq/conficker-worm>) · [Returned location](<https://web.archive.org/web/20200125132645/https://www.sans.org/security-resources/malwarefaq/conficker-worm>) · HTTP 200 · 2026-12-10T18:24:52.342109+00:00.
Edition SHA-256 · `afeb047fb20ed80a3eb6a4af53a7ab372cb9240e9d2be463b628d5f1838c8cc2`.

**Source reports** · The Conficker report identifies the host's UTC calendar date as an input to generating names.
MC warrant · supported · [T1124-clock](#T1124-clock), [T1124-derived](#T1124-derived) · elements m. The report describes a dependency on the date. It does not establish which clock supplied a particular sample's input.
Passage · /html[1]/body[1]/div[2]/div[3]/div[2]/div[1]/div[1]/div[1]/div[2]/p[7] · normalized characters [1293, 1923) · `2285350540995c03532cee8a` · parser atlas-html-blocks/1 · block SHA-256 `7ead117b77d738deb5f08c426fc9d4eda81759ceeff06d3994ba728b9cdbd958`.

**Trend Micro Conficker** · passage supported. Trend Micro. (2014, March 18). Conficker. Retrieved February 18, 2021.

Citation `relationship--3074f3bd-5a30-4ad2-9a2c-45b1573a454e@2026-04-29T14:23:05.977Z/external_references/1` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · CONFICKER - Threat Encyclopedia \| Trend Micro (US).

61 parsed blocks · 1 topical · 1 selected for contextual review.
[Cited source](<https://www.trendmicro.com/vinfo/us/threat-encyclopedia/malware/conficker>) · [Returned location](<https://www.trendmicro.com/vinfo/us/threat-encyclopedia/malware/conficker>) · HTTP 200 · 2026-12-10T18:24:52.343482+00:00.
Edition SHA-256 · `1fd1381568bb8396ad856419d6d9ae33cb5ce046824d6282d36a198b242e3334`.

**Source reports** · The Conficker entry describes consulting external time services for the current date.
MC warrant · supported · [T1124-remote](#T1124-remote) · elements m. This establishes the reported purpose of the requests. A successfully returned date is unverified.
Passage · /html[1]/body[1]/main[1]/div[1]/div[1]/section[2]/div[1]/div[1]/div[1]/div[1]/section[2]/section[1]/div[1]/div[5]/section[1]/section[1]/div[4]/p[15] · normalized characters [0, 154) · `d9232c3c61c5eebbd9e910f2` · parser atlas-html-blocks/1 · block SHA-256 `260935bf16d99d6b70e811ab6ae48f104c7c5fde53ad76559682c784cf041d4d`.

<a id="relationship--4a5b8515-18ee-45bb-a1e7-48ede93bf56a"></a>
#### Crimson · S0115

`relationship--4a5b8515-18ee-45bb-a1e7-48ede93bf56a` @ 2026-04-29T14:23:06.027Z · catalog only.

Subject revision · `malware--326af1cd-78e7-45b7-a326-125d2f7ef8f2` @ 2025-04-16T20:38:01.622Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **Date and time value** (catalog). Crimson can determine both date and time on a host. These are parts of the same calendar reading.

**Kaspersky Transparent Tribe August 2020** · no topic match in parsed blocks. Dedola, G. (2020, August 20). Transparent Tribe: Evolution analysis, part 1. Retrieved September 2, 2021.

Citation `relationship--4a5b8515-18ee-45bb-a1e7-48ede93bf56a@2026-04-29T14:23:06.027Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · Transparent Tribe: Evolution analysis, part 1 \| Securelist.

212 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://securelist.com/transparent-tribe-part-1/98127/>) · [Returned location](<https://securelist.com/transparent-tribe-part-1/98127/>) · HTTP 200 · 2026-12-10T18:24:52.401561+00:00.
Edition SHA-256 · `22f4960c36becb2e4067b9199ced9b6d8cb5a32d4b601e76e7ad167a254b96b8`.

<a id="relationship--83c913fb-b9e4-4468-b3e2-976d59e32e9c"></a>
#### CURIUM · G1012

`relationship--83c913fb-b9e4-4468-b3e2-976d59e32e9c` @ 2026-07-31T18:47:51.387Z · catalog only.

Subject revision · `intrusion-set--3ea7add5-5b8f-45d8-b1f1-905d2729d62a` @ 2026-07-31T18:47:50.794Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **Mechanism unspecified** (catalog). CURIUM deployed a mechanism to check system time following a compromise. The timing of deployment gives context only.

**PWC Yellow Liderc 2023** · attribution or scope challenged. PwC Threat Intelligence. (2023, October 25). Yellow Liderc ships its scripts and delivers IMAPLoader malware. Retrieved August 14, 2024.

Citation `relationship--83c913fb-b9e4-4468-b3e2-976d59e32e9c@2026-07-31T18:47:51.387Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · Yellow Liderc ships its scripts and delivers IMAPLoader malware.

183 parsed blocks · 1 topical · 1 selected for contextual review.
[Cited source](<https://www.pwc.com/gx/en/issues/cybersecurity/cyber-threat-intelligence/yellow-liderc-ships-its-scripts-delivers-imaploader-malware.html>) · [Returned location](<https://www.pwc.com/gx/en/issues/cybersecurity/cyber-threat-intelligence/yellow-liderc-ships-its-scripts-delivers-imaploader-malware.html>) · HTTP 200 · 2026-12-10T18:24:52.446985+00:00.
Edition SHA-256 · `07364cf5b1a5fbcfcb2cc04074a36ef8ea5ed18495d92ddacef85fbfcc667dac`.

**Scope challenge** · The candidate date belongs to a binary's compilation metadata. It does not establish that CURIUM checked the victim's current clock.

<a id="relationship--b19ff9ec-1a64-4401-9bbd-e3af5a13ec7f"></a>
#### DarkGate · S1111

`relationship--b19ff9ec-1a64-4401-9bbd-e3af5a13ec7f` @ 2026-04-29T14:23:06.168Z · report passage.

Subject revision · `malware--6f6f67c9-556d-4459-95c2-78d272190e52` @ 2026-05-12T15:12:00.735Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **Epoch value** (catalog). DarkGate explicitly queries epoch time and captures time during profiling, supporting a clock value in the process.
- [T1124-artifact](#T1124-artifact) · **Date-bearing filename** (catalog and report). The date is included in a created log filename. This placement requires a named artifact as well as a clock field.

Catalog qualification · The catalog does not state that the epoch query supplies the filename in the same execution.

**Ensilo Darkgate 2018** · passage supported. Adi Zeligson &amp; Rotem Kerner. (2018, November 13). Enter The DarkGate - New Cryptocurrency Mining and Ransomware Campaign. Retrieved February 9, 2024.

Citation `relationship--b19ff9ec-1a64-4401-9bbd-e3af5a13ec7f@2026-04-29T14:23:06.168Z/external_references/0` · 2 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · Enter The DarkGate - New Cryptocurrency Mining and Ransomware Campaign.

272 parsed blocks · 1 topical · 1 selected for contextual review.
[Cited source](<https://www.fortinet.com/blog/threat-research/enter-the-darkgate-new-cryptocurrency-mining-and-ransomware-campaign>) · [Returned location](<https://www.fortinet.com/blog/threat-research/enter-the-darkgate-new-cryptocurrency-mining-and-ransomware-campaign>) · HTTP 200 · 2026-12-10T18:24:52.793947+00:00.
Edition SHA-256 · `9490037433b97665f38e794f4932e11ec6afda2d1f6064e291b85ddee8e7441e`.

**Source reports** · The DarkGate analysis identifies the host's current date as part of the name of a saved log.
MC warrant · supported · [T1124-artifact](#T1124-artifact) · elements m, Q. The reported filename does not establish the separate epoch-time query described in ATT&amp;CK.
Passage · /html[1]/body[1]/div[1]/div[1]/div[2]/div[1]/div[38]/p[1] · normalized characters [32, 300) · `ab51d26d0e0cb567cfe2e7a1` · parser atlas-html-blocks/1 · block SHA-256 `47a3802d243674b2d13a151425e65b1b2be75b54d7f5c472a597c8ba6229983a`.

**Trellix Darkgate 2023** · unavailable. Ernesto Fernández Provecho, Pham Duy Phuc, Ciana Driscoll &amp; Vinoo Thomas. (2023, November 21). The Continued Evolution of the DarkGate Malware-as-a-Service. Retrieved February 9, 2024.

Citation `relationship--b19ff9ec-1a64-4401-9bbd-e3af5a13ec7f@2026-04-29T14:23:06.168Z/external_references/1` · 1 description marker(s).

Identity · HTTP 403. Observed title · —.

0 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://www.trellix.com/blogs/research/the-continued-evolution-of-the-darkgate-malware-as-a-service/>) · [Returned location](<https://www.trellix.com/blogs/research/the-continued-evolution-of-the-darkgate-malware-as-a-service/>) · HTTP 403 · 2026-12-10T18:24:52.876845+00:00.

<a id="relationship--9158696f-fdc6-4869-a395-5d94c7c13d26"></a>
#### Darkhotel · G0012

`relationship--9158696f-fdc6-4869-a395-5d94c7c13d26` @ 2026-07-31T18:48:11.986Z · catalog only.

Subject revision · `intrusion-set--9e729a7e-0dd6-4097-95bf-db8d64911383` @ 2026-07-31T18:48:11.260Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **Software-mediated read** (catalog). Darkhotel is attributed a time-reading capability through its malware. Neither the program nor clock representation is identified.

**Lastline DarkHotel Just In Time Decryption Nov 2015** · unavailable. Arunpreet Singh, Clemens Kolbitsch. (2015, November 5). Defeating Darkhotel Just-In-Time Decryption. Retrieved April 15, 2021.

Citation `relationship--9158696f-fdc6-4869-a395-5d94c7c13d26@2026-07-31T18:48:11.986Z/external_references/0` · 1 description marker(s).

Identity · curl 28: curl: (28) Failed to connect to www.lastline.com port 443 after 6005 ms: Timeout was reached. Observed title · —.

0 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://www.lastline.com/labsblog/defeating-darkhotel-just-in-time-decryption/>) · [Returned location](<https://www.lastline.com/labsblog/defeating-darkhotel-just-in-time-decryption/>) · HTTP unavailable · 2026-12-10T18:24:52.883437+00:00.

<a id="relationship--5113edc5-a4ee-4888-89b1-0c3353ea05da"></a>
#### DarkWatchman · S0673

`relationship--5113edc5-a4ee-4888-89b1-0c3353ea05da` @ 2026-04-29T14:23:06.036Z · report passage.

Subject revision · `malware--63686509-069b-4143-99ea-4e59cad6cb2a` @ 2024-08-26T16:28:39.922Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-zone](#T1124-zone) · **Configuration read** (catalog and report). DarkWatchman collects the time zone as one of two temporal fields.
- [T1124-elapsed](#T1124-elapsed) · **Uptime value** (catalog and report). The other DarkWatchman field is uptime. It describes elapsed runtime, independent of zone configuration.

**Prevailion DarkWatchman 2021** · passage supported. Smith, S., Stafford, M. (2021, December 14). DarkWatchman: A new evolution in fileless techniques. Retrieved January 10, 2022.

Citation `relationship--5113edc5-a4ee-4888-89b1-0c3353ea05da@2026-04-29T14:23:06.036Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · DarkWatchman: A new evolution in fileless techniques. - Prevailion.

201 parsed blocks · 5 topical · 4 selected for contextual review.
[Cited source](<https://web.archive.org/web/20220629230035/https://www.prevailion.com/darkwatchman-new-fileless-techniques/>) · [Returned location](<https://web.archive.org/web/20220629230035/https://www.prevailion.com/darkwatchman-new-fileless-techniques/>) · HTTP 200 · 2026-12-10T18:24:53.120845+00:00.
Edition SHA-256 · `12056025beb7c838b0c607329caf2e5a69471490a4d65ed8457f59df619abeb0`.

**Source reports** · The DarkWatchman report lists the victim machine's zone among collected host attributes.
MC warrant · supported · [T1124-zone](#T1124-zone) · elements m, Q. The report supplies a field description, not its value or geographic meaning.
Passage · /html[1]/body[1]/div[2]/div[1]/div[1]/div[1]/p[82] · normalized characters [510, 921) · `a191a7418d7711657ef928f6` · parser atlas-html-blocks/1 · block SHA-256 `9f0c8b5301b3b5373eefabe6ca32edeb4ba42c370cd58a548e1df91c400436f1`.

**Source reports** · The DarkWatchman analysis explicitly describes obtaining operating-system uptime and using it in a condition.
MC warrant · supported · [T1124-elapsed](#T1124-elapsed) · elements m, Q. A relative runtime value is supported. No wall-clock instant is supplied.
Passage · /html[1]/body[1]/div[2]/div[1]/div[1]/div[1]/p[86] · normalized characters [0, 312) · `84473dd557dacaa60adeeca4` · parser atlas-html-blocks/1 · block SHA-256 `69836f7305467575ad3aa17f3d28ce8cce0b63e67c6da2ad038eb0ae72310865`.

<a id="relationship--5c6dfc28-fa7c-4941-a144-890a428f9951"></a>
#### DCSrv · S1033

`relationship--5c6dfc28-fa7c-4941-a144-890a428f9951` @ 2026-04-29T14:23:06.051Z · report passage.

Subject revision · `malware--5633ffd3-81ef-4f98-8f93-4896b03998f0` @ 2024-04-11T02:39:27.698Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **Current time value** (catalog). DCSrv uses current host time as a comparison operand.
- [T1124-decision](#T1124-decision) · **Threshold comparison** (catalog and report). The catalog describes comparison with a configured value for a start decision. Evidence for the verdict is distinct from evidence for completion of a subsequent task.

**Checkpoint MosesStaff Nov 2021** · passage supported. Checkpoint Research. (2021, November 15). Uncovering MosesStaff techniques: Ideology over Money. Retrieved August 11, 2022.

Citation `relationship--5c6dfc28-fa7c-4941-a144-890a428f9951@2026-04-29T14:23:06.051Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · Uncovering MosesStaff techniques: Ideology over Money - Check Point Research.

177 parsed blocks · 2 topical · 2 selected for contextual review.
[Cited source](<https://research.checkpoint.com/2021/mosesstaff-targeting-israeli-companies/>) · [Returned location](<https://research.checkpoint.com/2021/mosesstaff-targeting-israeli-companies/>) · HTTP 200 · 2026-12-10T18:24:53.173713+00:00.
Edition SHA-256 · `92d4f783c8416044170696fb6e1096eb4b927f546b0936c9937c4447ab2a6541`.

**Source reports** · The DCSrv analysis describes a comparison between current time and a configured value.
MC warrant · supported · [T1124-decision](#T1124-decision) · elements P, m. The caption and adjoining analysis establish the two required inputs. No result from a specific comparison is shown.
Passage · /html[1]/body[1]/section[1]/div[1]/div[1]/div[1]/div[2]/p[54] · normalized characters [0, 106) · `2bcd531704cd6f35030472c3` · parser atlas-html-blocks/1 · block SHA-256 `f1a5751da742a2c4b1a9a56e1d454fa862fe32b575b4d8e1116ae3c04be3e15b`.

<a id="relationship--b59cba59-e191-4a12-aa82-1a74ec59df48"></a>
#### DEADWOOD · S1134

`relationship--b59cba59-e191-4a12-aa82-1a74ec59df48` @ 2026-04-29T14:23:06.173Z · catalog only.

Subject revision · `malware--f2e6af17-3828-4f10-88e7-343591618ddb` @ 2024-08-26T18:34:46.859Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-decision](#T1124-decision) · **Threshold comparison** (catalog). DEADWOOD uses the relationship between system time and a stored timestamp to determine readiness to proceed.

Alternatives · The described marker conveys a decision. Membership in the time-bearing-artifact core would require the marker itself to store a time value.

**SentinelOne Agrius 2021** · no topic match in parsed blocks. Amitai Ben &amp; Shushan Ehrlich. (2021, May). From Wiper to Ransomware: The Evolution of Agrius. Retrieved May 21, 2024.

Citation `relationship--b59cba59-e191-4a12-aa82-1a74ec59df48@2026-04-29T14:23:06.173Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · From Wiper To Ransomware The Evolution Of Agrius.

14 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://assets.sentinelone.com/sentinellabs/evol-agrius>) · [Returned location](<https://assets.sentinelone.com/sentinellabs/evol-agrius>) · HTTP 200 · 2026-12-10T18:24:53.323175+00:00.
Edition SHA-256 · `71c85c4d6fdf95af2ce14578667b60942ac7c7a0970298b0a376a7e976694f58`.

<a id="relationship--52516649-550a-4930-8ed1-27391aad0379"></a>
#### DRATzarus · S0694

`relationship--52516649-550a-4930-8ed1-27391aad0379` @ 2026-04-29T14:23:06.038Z · catalog only.

Subject revision · `malware--56aa3c82-ed40-4b5a-84bf-7231356d9e96` @ 2025-04-16T20:38:09.054Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **System time interface** (catalog). DRATzarus is attributed a system-time interface that returns a clock representation.
- [T1124-elapsed](#T1124-elapsed) · **Tick counter** (catalog). Its separately named tick-count interface denotes a relative counter. This interpretation uses the type of the named interface.

Catalog qualification · The row describes inspection. It does not provide the returned values.

**ClearSky Lazarus Aug 2020** · unreadable. ClearSky Research Team. (2020, August 13). Operation 'Dream Job' Widespread North Korean Espionage Campaign. Retrieved December 20, 2021.

Citation `relationship--52516649-550a-4930-8ed1-27391aad0379@2026-04-29T14:23:06.038Z/external_references/0` · 1 description marker(s).

Identity · no native text blocks. Observed title · —.

0 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://www.clearskysec.com/wp-content/uploads/2020/08/Dream-Job-Campaign.pdf>) · [Returned location](<https://www.clearskysec.com/wp-content/uploads/2020/08/Dream-Job-Campaign.pdf>) · HTTP 200 · 2026-12-10T18:24:53.430360+00:00.
Edition SHA-256 · `d02032286070b4dd9d8fbd985a7bdca8af8edf52b89ff177db3bfcb2c8a9c43d`.

<a id="relationship--bed5ccbe-02dd-4736-ac42-ce0cce7f6dad"></a>
#### DUSTTRAP · S1159

`relationship--bed5ccbe-02dd-4736-ac42-ce0cce7f6dad` @ 2026-04-29T14:23:06.186Z · catalog only.

Subject revision · `malware--33139388-de0c-49ff-862a-041c315b142d` @ 2024-09-21T07:20:52.417Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **Current time value** (catalog). DUSTTRAP explicitly reads current system time.
- [T1124-artifact](#T1124-artifact) · **Log record** (catalog). DUSTTRAP writes the time to a log file. The written field supplies an artifact-level postcondition beyond the immediate read.

**Google Cloud APT41 2024** · unavailable. Mike Stokkel et al. (2024, July 18). APT41 Has Arisen From the DUST. Retrieved September 16, 2024.

Citation `relationship--bed5ccbe-02dd-4736-ac42-ce0cce7f6dad@2026-04-29T14:23:06.186Z/external_references/0` · 1 description marker(s).

Identity · curl 56: curl: (56) Failure writing output to destination, passed 1186 returned 0. Observed title · —.

0 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://cloud.google.com/blog/topics/threat-intelligence/apt41-arisen-from-dust>) · [Returned location](<https://cloud.google.com/blog/topics/threat-intelligence/apt41-arisen-from-dust>) · HTTP unavailable · 2026-12-10T18:24:53.516765+00:00.

<a id="relationship--4467fb1b-60fe-4e13-a32a-8c1f60a66782"></a>
#### Egregor · S0554

`relationship--4467fb1b-60fe-4e13-a32a-8c1f60a66782` @ 2026-04-29T14:23:06.018Z · catalog only.

Subject revision · `malware--cc4c1287-9c86-4447-810c-744f3880ec37` @ 2025-04-25T14:44:43.318Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **Local time** (catalog). Egregor has functionality to query local or system time. A capability is the stated level of attribution.

**JoeSecurity Egregor 2020** · unavailable. Joe Security. (n.d.). Analysis Report fasm.dll. Retrieved November 17, 2024.

Citation `relationship--4467fb1b-60fe-4e13-a32a-8c1f60a66782@2026-04-29T14:23:06.018Z/external_references/0` · 1 description marker(s).

Identity · HTTP 403. Observed title · —.

0 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://www.joesandbox.com/analysis/326673/0/pdf>) · [Returned location](<https://www.joesandbox.com/analysis/326673/0/pdf>) · HTTP 403 · 2026-12-10T18:24:53.719396+00:00.

<a id="relationship--16f64842-8ba8-4827-a47f-e7d665f942ae"></a>
#### Epic · S0091

`relationship--16f64842-8ba8-4827-a47f-e7d665f942ae` @ 2026-04-29T14:23:05.935Z · catalog only.

Subject revision · `malware--6b62e336-176f-417b-856a-8552dd8c44e1` @ 2025-10-22T02:34:29.842Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **Calendar fields** (catalog). Epic obtains system time and date with a command.
- [T1124-zone](#T1124-zone) · **Configuration read** (catalog). The same entry explicitly lists a zone value. Adjacent calendar fields do not subsume this setting.

**Kaspersky Turla** · identity open. Kaspersky Lab's Global Research and Analysis Team. (2014, August 7). The Epic Turla Operation: Solving some of the mysteries of Snake/Uroburos. Retrieved December 11, 2014.

Citation `relationship--16f64842-8ba8-4827-a47f-e7d665f942ae@2026-04-29T14:23:05.935Z/external_references/0` · 1 description marker(s).

Identity · observed title differs from bibliography. Observed title · The Epic Turla Operation \| Securelist.

332 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://securelist.com/the-epic-turla-operation/65545/>) · [Returned location](<https://securelist.com/the-epic-turla-operation/65545/>) · HTTP 200 · 2026-12-10T18:24:53.743882+00:00.
Edition SHA-256 · `7fcd6db9863f53069ae7cd59f4b251de2f5e94c3c6f3dad6931cc49af7d272cd`.

<a id="relationship--0c3f8b3b-a6a3-472c-b792-6f5c7ccfbb24"></a>
#### EvilBunny · S0396

`relationship--0c3f8b3b-a6a3-472c-b792-6f5c7ccfbb24` @ 2026-04-29T14:23:05.920Z · report passage.

Subject revision · `malware--a8a778f5-0035-4870-bb25-53dc05029586` @ 2024-08-05T18:21:34.265Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **System time interface** (catalog and report). EvilBunny is linked to system-clock reads within a broader environmental check.
- [T1124-elapsed](#T1124-elapsed) · **Tick counter** (catalog and report). A separate relative counter is named among the collected time metrics.

Alternatives · An environmental verdict would require the rule and a decision outcome. The catalog describes the reason for collecting metrics.

**Cyphort EvilBunny Dec 2014** · passage supported. Marschalek, M.. (2014, December 16). EvilBunny: Malware Instrumented By Lua. Retrieved June 28, 2019.

Citation `relationship--0c3f8b3b-a6a3-472c-b792-6f5c7ccfbb24@2026-04-29T14:23:05.920Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · Cyphort » Blog Archive EvilBunny: Malware Instrumented By Lua - Cyphort.

73 parsed blocks · 1 topical · 1 selected for contextual review.
[Cited source](<https://web.archive.org/web/20150311013500/http://www.cyphort.com/evilbunny-malware-instrumented-lua/>) · [Returned location](<https://web.archive.org/web/20150311013500/http://www.cyphort.com/evilbunny-malware-instrumented-lua/>) · HTTP 200 · 2026-12-10T18:24:53.803635+00:00.
Edition SHA-256 · `bd4371176769d5881107c420c92f005534427ac605849eb87c4ba2c7c837092d`.

**Source reports** · The EvilBunny analysis describes repeated readings from clock and relative-counter interfaces and computing differences.
MC warrant · supported · [T1124-clock](#T1124-clock), [T1124-elapsed](#T1124-elapsed) · elements m. The paragraph establishes the measurements. No independent environmental verdict is inferred here.
Passage · /html[1]/body[1]/div[1]/div[3]/div[1]/div[2]/div[1]/p[17] · normalized characters [42, 621) · `034b125b6a3cccff7a77366a` · parser atlas-html-blocks/1 · block SHA-256 `958089ba8b852ff3655bce18abbb7879187b3e7feca708d6bf08aaa0851e2c56`.

<a id="relationship--8b6dbaf7-d578-4bc6-8f16-07e7c1aeedc8"></a>
#### FELIXROOT · S0267

`relationship--8b6dbaf7-d578-4bc6-8f16-07e7c1aeedc8` @ 2026-04-29T14:23:06.115Z · report passage.

Subject revision · `malware--cf8df906-179c-4a78-bd6e-6605e30f6624` @ 2024-11-17T16:15:55.203Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-zone](#T1124-zone) · **Configuration read** (catalog and report). FELIXROOT gathers the victim's time-zone information. Neither a clock instant nor a change in the zone is claimed.

**ESET GreyEnergy Oct 2018** · passage supported. Cherepanov, A. (2018, October). GREYENERGY A successor to BlackEnergy. Retrieved November 15, 2018.

Citation `relationship--8b6dbaf7-d578-4bc6-8f16-07e7c1aeedc8@2026-04-29T14:23:06.115Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · GREYENERGY White Paper // October 2018 // Author: Anton Cherepanov TLP: WHITE GREYENERGY A successor to BlackEnergy.

211 parsed blocks · 6 topical · 4 selected for contextual review.
[Cited source](<https://www.welivesecurity.com/wp-content/uploads/2018/10/ESET_GreyEnergy.pdf>) · [Returned location](<https://web-assets.esetstatic.com/wls/2018/10/ESET_GreyEnergy.pdf>) · HTTP 200 · 2026-12-10T18:24:53.956295+00:00.
Edition SHA-256 · `ba411ca4dc3967152f10bc0fad1e912e5241bc4eeec41b6eb62356fa22783f72`.

**Source reports** · ESET includes the time zone among the system information gathered by GreyEnergy mini, identified in the report as FELIXROOT.
MC warrant · supported · [T1124-zone](#T1124-zone) · elements m, Q. The subject binding comes from the surrounding PDF section. Zone information alone does not establish location.
Passage · page 6, paragraph 8 · normalized characters [32, 306) · `84a251882e6f2fa25b8e5c31` · parser atlas-pdf-native/1 · block SHA-256 `1f0794dd32109c323a9f7ff2471a380998651bf8297e174009f8aecfca557062`.

<a id="relationship--b846a531-6945-45d6-86f1-7964645d2ef7"></a>
#### FIN7 · G0046

`relationship--b846a531-6945-45d6-86f1-7964645d2ef7` @ 2026-07-31T20:48:32.156Z · report passage.

Subject revision · `intrusion-set--3753cc21-2dae-4dfb-8481-d004e74502cc` @ 2026-07-31T20:48:31.412Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.


Catalog qualification · FIN7's row reports invocation of a utility with both local and remote time operations. It gives neither the selected target nor a returned temporal field. The Net software row describes both available modes.

Alternatives · The separately cited Microsoft Net reference describes a remote display mode when the utility is invoked without parameters. The actor entry could be abbreviating the invocation. The selected authority and actual output remain unobserved.

**BlackBerry_FIN7_April2024** · identity open.  The BlackBerry Research and Intelligence Team. (2024, April 17). Threat Group FIN7 Targets the U.S. Automotive Industry. Retrieved May 1, 2025.

Citation `relationship--b846a531-6945-45d6-86f1-7964645d2ef7@2026-07-31T20:48:32.156Z/external_references/0` · 1 description marker(s).

Identity · observed title differs from bibliography. Observed title · Secure Communications Blog.

11 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://blogs.blackberry.com/en/2024/04/fin7-targets-the-united-states-automotive-industry>) · [Returned location](<https://www.blackberry.com/en/secure-communications/insights/blog>) · HTTP 200 · 2026-12-10T18:24:53.959375+00:00.
Edition SHA-256 · `5b0362153261dd870d56061a794f1bdd70d5cd3432f166b58981fc5ef13ab34e`.

**Alternate edition · attributed republication** · The article title matches the ATT&amp;CK bibliography exactly. The page credits the original BlackBerry blog publication on April 17, 2024, matching the cited date. Retrieved 2026-12-10T18:32:02.423910+00:00 (HTTP 200).
[Publisher location](<https://arcticwolf.com/resources/blog/fin7-targets-the-united-states-automotive-industry/>) · edition `82c26152d2b8e964ae6a81ab0af796360fc9d15506c6ddfe57a2be44e494eb74` · /html[1]/body[1]/div[1]/div[1]/div[2]/section[2]/div[1]/div[1]/div[1]/section[4]/div[1]/div[2]/div[1]/div[1]/div[1]/div[6]/table[5]/tbody[1]/tr[7], [44, 106).
Source reports · The republished analysis attributes use of a system-time discovery query to a script in the FIN7 case. The source names the query and supplies neither its time authority nor a returned value. Whether the script obtained local or remote time, and whether a result was consumed, remain open.

<a id="relationship--856ebcb0-cfec-484a-a741-900bb4d7f38a"></a>
#### FunnyDream · S1044

`relationship--856ebcb0-cfec-484a-a741-900bb4d7f38a` @ 2026-04-29T14:23:06.107Z · report passage.

Subject revision · `malware--be25c1c0-1590-4219-a3d5-6f31799d1d1b` @ 2024-04-11T02:30:25.854Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **Current time value** (catalog and report). FunnyDream checks system time to assist file-change interpretation. The current-time check is explicit.
- [T1124-artifact](#T1124-artifact) · **A file-monitoring component described in the FunnyDream toolset report saves the time of a completed listing for later comparisons.** (report). A file-monitoring component described in the FunnyDream toolset report saves the time of a completed listing for later comparisons.

Alternatives · Retrieval of an actual file-event timestamp needs separate evidence.

**Bitdefender FunnyDream Campaign November 2020** · passage supported. Vrabie, V. (2020, November). Dissecting a Chinese APT Targeting South Eastern Asian Government Institutions. Retrieved September 19, 2022.

Citation `relationship--856ebcb0-cfec-484a-a741-900bb4d7f38a@2026-04-29T14:23:06.107Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · WHITEPAPER web use only Dissecting a Chinese APT Targeting South Eastern Asian Government Institutions www.bitdefender.com.

257 parsed blocks · 5 topical · 4 selected for contextual review.
[Cited source](<https://www.bitdefender.com/files/News/CaseStudies/study/379/Bitdefender-Whitepaper-Chinese-APT.pdf>) · [Returned location](<https://www.bitdefender.com/files/News/CaseStudies/study/379/Bitdefender-Whitepaper-Chinese-APT.pdf>) · HTTP 200 · 2026-12-10T18:24:52.076062+00:00.
Edition SHA-256 · `9ec7501e85bb0279cefaf4654359f0d0c6c71e72b0ff1de056d7ad7e3ae0e38e`.

**Source reports** · A file-monitoring component described in the FunnyDream toolset report saves the time of a completed listing for later comparisons.
MC warrant · partial · [T1124-clock](#T1124-clock), [T1124-artifact](#T1124-artifact) · elements m, Q. The attribution is to the FilePakMonitor component in this toolset, not to every FunnyDream binary.
Passage · page 19, paragraph 12 · normalized characters [99, 729) · `2ebd34afe2229b25d71eea20` · parser atlas-pdf-native/1 · block SHA-256 `37f3ed8a162458c3f0399a8998f32372b405ea8c8f71c08407e456b353875006`.

<a id="relationship--1b6ef810-3d1b-400e-88ea-171618266f54"></a>
#### GlassWorm · S9010

`relationship--1b6ef810-3d1b-400e-88ea-171618266f54` @ 2026-04-29T14:23:05.942Z · catalog only.

Subject revision · `malware--809bc57b-4d4c-43de-b698-448334ed8185` @ 2026-04-24T02:39:02.116Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-zone](#T1124-zone) · **Configuration read** (catalog). GlassWorm can check the device's time zone. The entry names no target value for a comparison.

**Socket GlassWorm January 2026** · no topic match in parsed blocks. Kirill Boychenko. (2026, January 31). GlassWorm Loader Hits Open VSX via Developer Account Compromise. Retrieved April 10, 2026.

Citation `relationship--1b6ef810-3d1b-400e-88ea-171618266f54@2026-04-29T14:23:05.942Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · GlassWorm Loader Hits Open VSX via Developer Account Compromise \| Socket.

84 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://socket.dev/blog/glassworm-loader-hits-open-vsx-via-suspected-developer-account-compromise>) · [Returned location](<https://socket.dev/blog/glassworm-loader-hits-open-vsx-via-suspected-developer-account-compromise>) · HTTP 200 · 2026-12-10T18:24:54.781303+00:00.
Edition SHA-256 · `bf9fbe3303261050f395d2a9f53ce2e364044a8592a9f1d014901d13bde6147e`.

<a id="relationship--2ff84270-830f-4de8-b93c-4ee3a9a46781"></a>
#### GoldMax · S0588

`relationship--2ff84270-830f-4de8-b93c-4ee3a9a46781` @ 2026-04-29T14:23:05.975Z · report passage.

Subject revision · `malware--5c747acd-47f0-4c5a-b9e5-213541fc01e0` @ 2024-04-11T02:26:45.606Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **Date and time value** (catalog). GoldMax checks the host date-time value.
- [T1124-decision](#T1124-decision) · **Threshold comparison** (catalog and report). A comparison to a stored trigger value produces a temporal verdict.
- [T1124-transfer](#T1124-transfer) · **Time carried with data** (catalog). The catalog also attributes the capability to send a current timestamp. This does not tie every comparison to a send.

**MSTIC NOBELIUM Mar 2021** · passage supported. Nafisi, R., Lelli, A. (2021, March 4). GoldMax, GoldFinder, and Sibot: Analyzing NOBELIUM’s layered persistence. Retrieved March 8, 2021.

Citation `relationship--2ff84270-830f-4de8-b93c-4ee3a9a46781@2026-04-29T14:23:05.975Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · GoldMax, GoldFinder, and Sibot: Analyzing NOBELIUM’s layered persistence \| Microsoft Security Blog.

202 parsed blocks · 2 topical · 2 selected for contextual review.
[Cited source](<https://www.microsoft.com/security/blog/2021/03/04/goldmax-goldfinder-sibot-analyzing-nobelium-malware/>) · [Returned location](<https://www.microsoft.com/en-us/security/blog/2021/03/04/goldmax-goldfinder-sibot-analyzing-nobelium-malware/>) · HTTP 200 · 2026-12-10T18:24:54.820683+00:00.
Edition SHA-256 · `8df993778432be0846919b033431ee8f64e0dcb192d82d97e46cddc40348a682`.

**Source reports** · Microsoft describes GoldMax comparing the host's date-time reading with a value loaded from its configuration.
MC warrant · supported · [T1124-decision](#T1124-decision) · elements P, m. These are explicit inputs. A particular host's comparison outcome and a timestamp transmission are unreported in this passage.
Passage · /html[1]/body[1]/div[1]/main[1]/div[2]/div[2]/div[1]/p[22] · normalized characters [96, 412) · `edb58474ce6c0e19bea02c60` · parser atlas-html-blocks/1 · block SHA-256 `25213423b8e05c809352e73666a16622c01c16492b5147ed1bb157b04af8ccab`.

**FireEye SUNSHUTTLE Mar 2021** · identity open. Smith, L., Leathery, J., Read, B. (2021, March 4). New SUNSHUTTLE Second-Stage Backdoor Uncovered Targeting U.S.-Based Entity; Possible Connection to UNC2452. Retrieved March 12, 2021.

Citation `relationship--2ff84270-830f-4de8-b93c-4ee3a9a46781@2026-04-29T14:23:05.975Z/external_references/1` · 1 description marker(s).

Identity · observed title differs from bibliography. Observed title · Mandiant Cybersecurity Consulting \| Google Cloud.

847 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://www.fireeye.com/blog/threat-research/2021/03/sunshuttle-second-stage-backdoor-targeting-us-based-entity.html>) · [Returned location](<https://cloud.google.com/security/mandiant>) · HTTP 200 · 2026-12-10T18:24:54.826639+00:00.
Edition SHA-256 · `03c0bf9c0b6e893dde8ef615b648fac0e3b38b4d0f6a4dd8a17e10993914703e`.

<a id="relationship--509a61b8-292e-4292-b4e8-c1c9901582ec"></a>
#### Grandoreiro · S0531

`relationship--509a61b8-292e-4292-b4e8-c1c9901582ec` @ 2026-04-29T14:23:06.035Z · catalog only.

Subject revision · `malware--958b5d06-8bb0-4c5b-a2e7-0130fe654ac7` @ 2024-04-11T02:25:51.549Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-remote](#T1124-remote) · **External time-information service** (catalog). Grandoreiro is described as determining time via an external information service. This requires a service response rather than a local clock read.

Catalog qualification · Whether the returned value is an authoritative reading of the victim clock is unknown.

**ESET Grandoreiro April 2020** · no topic match in parsed blocks. ESET. (2020, April 28). Grandoreiro: How engorged can an EXE get?. Retrieved November 13, 2020.

Citation `relationship--509a61b8-292e-4292-b4e8-c1c9901582ec@2026-04-29T14:23:06.035Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · Grandoreiro: How engorged can an EXE get?.

123 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://www.welivesecurity.com/2020/04/28/grandoreiro-how-engorged-can-exe-get/>) · [Returned location](<https://www.eset.com/blog/en/research/grandoreiro-how-engorged-can-exe-get/>) · HTTP 200 · 2026-12-10T18:24:54.833118+00:00.
Edition SHA-256 · `a357aa31746a507ccd51541d042681183435287c7ee9a681f3076af5939b66c4`.

<a id="relationship--33e3573b-0f18-417c-be17-727863fc21ec"></a>
#### GravityRAT · S0237

`relationship--33e3573b-0f18-417c-be17-727863fc21ec` @ 2026-04-29T14:23:05.988Z · catalog only.

Subject revision · `malware--1d1fce2f-0db5-402b-9843-4278a0694637` @ 2024-04-11T02:25:20.119Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **Date and time value** (catalog). GravityRAT's listed output is system date and time. A single reading can carry both fields.

**Talos GravityRAT** · no topic match in parsed blocks. Mercer, W., Rascagneres, P. (2018, April 26). GravityRAT - The Two-Year Evolution Of An APT Targeting India. Retrieved May 16, 2018.

Citation `relationship--33e3573b-0f18-417c-be17-727863fc21ec@2026-04-29T14:23:05.988Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · GravityRAT - The Two-Year Evolution Of An APT Targeting India.

100 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://blog.talosintelligence.com/2018/04/gravityrat-two-year-evolution-of-apt.html>) · [Returned location](<https://blog.talosintelligence.com/gravityrat-two-year-evolution-of-apt/>) · HTTP 200 · 2026-12-10T18:24:54.918704+00:00.
Edition SHA-256 · `1567971e41fce6988a10a2047cb6ac4fd2049f31546a44cdb6861c4d93ef907c`.

<a id="relationship--e2250609-d3e3-4297-8564-aff8516f8dc3"></a>
#### Green Lambert · S0690

`relationship--e2250609-d3e3-4297-8564-aff8516f8dc3` @ 2026-04-29T14:23:06.233Z · report passage.

Subject revision · `malware--59c8a28c-200c-4565-9af1-cbdb24870ba0` @ 2025-04-16T20:38:10.718Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **Date and time value** (catalog and report). Green Lambert can collect the date and time on a compromised host. The catalog gives no persistent output.

**Objective See Green Lambert for OSX Oct 2021** · unavailable. Sandvik, Runa. (2021, October 1). Made In America: Green Lambert for OS X. Retrieved March 21, 2022.

Citation `relationship--e2250609-d3e3-4297-8564-aff8516f8dc3@2026-04-29T14:23:06.233Z/external_references/0` · 1 description marker(s).

Identity · redirect outside bibliography/publisher HTTPS scope. Observed title · —.

0 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://objective-see.com/blog/blog_0x68.html>) · [Returned location](<https://objective-see.com/blog/blog_0x68.html>) · HTTP 301 · 2026-12-10T18:24:55.429215+00:00.

**Glitch-Cat Green Lambert ATTCK Oct 2021** · passage supported. Sandvik, Runa. (2021, October 18). Green Lambert and ATT&amp;CK. Retrieved November 17, 2024.

Citation `relationship--e2250609-d3e3-4297-8564-aff8516f8dc3@2026-04-29T14:23:06.233Z/external_references/1` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · Green Lambert and ATT&amp;CK — Glitch-Cat.

54 parsed blocks · 2 topical · 2 selected for contextual review.
[Cited source](<https://web.archive.org/web/20211018145402/https://www.glitch-cat.com/blog/green-lambert-and-attack>) · [Returned location](<https://web.archive.org/web/20211018145402/https://www.glitch-cat.com/blog/green-lambert-and-attack>) · HTTP 200 · 2026-12-10T18:24:55.505310+00:00.
Edition SHA-256 · `ff7011e629ccc02ed0c0f40e0b475038594744feec00a2b536b6dd069250ae39`.

**Source reports** · The Green Lambert report's ATT&amp;CK crosswalk lists determination of current date and time.
MC warrant · partial · [T1124-clock](#T1124-clock) · elements Q. This is a reporter-authored crosswalk, without a sample trace or description of the implementation.
Passage · /html[1]/body[1]/div[1]/main[1]/article[1]/section[1]/div[2]/div[1]/div[1]/article[1]/div[1]/div[2]/div[1]/div[1]/div[1]/div[1]/div[1]/div[1]/ul[5]/li[3] · normalized characters [0, 67) · `9d5fcd8b9042e59a8e207835` · parser atlas-html-blocks/1 · block SHA-256 `a6063b125f7c4965bf09806f89a28b02194466648bce7d88ddc12a39ec59b5be`.

<a id="relationship--3ce0fee3-3ad5-49b9-8213-871484674d93"></a>
#### GRIFFON · S0417

`relationship--3ce0fee3-3ad5-49b9-8213-871484674d93` @ 2026-04-29T14:23:06.008Z · report passage.

Subject revision · `malware--04fc1842-f9e4-47cf-8cb8-5c61becad142` @ 2025-04-25T14:42:33.402Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **Software-mediated read** (catalog). GRIFFON's reconnaissance module is described as capable of retrieving system date and time. The module is the stated route.
- [T1124-history](#T1124-history) · **The GRIFFON reconnaissance-module analysis reports retrieval of the operating system's installation date and time.** (report). The GRIFFON reconnaissance-module analysis reports retrieval of the operating system's installation date and time.

**SecureList Griffon May 2019** · passage supported. Namestnikov, Y. and Aime, F. (2019, May 8). FIN7.5: the infamous cybercrime rig “FIN7” continues its activities. Retrieved October 11, 2019.

Citation `relationship--3ce0fee3-3ad5-49b9-8213-871484674d93@2026-04-29T14:23:06.008Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · FIN7.5: the infamous cybercrime rig “FIN7” continues its activities \| Securelist.

208 parsed blocks · 1 topical · 1 selected for contextual review.
[Cited source](<https://securelist.com/fin7-5-the-infamous-cybercrime-rig-fin7-continues-its-activities/90703/>) · [Returned location](<https://securelist.com/fin7-5-the-infamous-cybercrime-rig-fin7-continues-its-activities/90703/>) · HTTP 200 · 2026-12-10T18:24:55.518769+00:00.
Edition SHA-256 · `577a6058134139e6a70cdf0046eaef1c0b7b58c81b9412d9b46ee975d8bd53d6`.

**Scope challenge** · The GRIFFON module passage specifies operating-system installation time. This is a historical event field. A current wall-clock reading remains uncorroborated by this passage.

**Source reports** · The GRIFFON reconnaissance-module analysis reports retrieval of the operating system's installation date and time.
MC warrant · supported · [T1124-history](#T1124-history) · elements m, Q. An installation timestamp is historical. The cited paragraph does not establish retrieval of the current time.
Passage · /html[1]/body[1]/main[1]/section[2]/div[1]/article[1]/div[1]/div[1]/div[1]/div[1]/div[1]/div[2]/div[1]/p[9] · normalized characters [231, 586) · `3fe29ed110b99e0ad229d024` · parser atlas-html-blocks/1 · block SHA-256 `ad0a5c80fb2e072b52c5a0f30ba06ca375c5581c64e1b74891dff85e8b5a5eba`.

<a id="relationship--4113afe0-e84a-44ba-9180-3033de06d72e"></a>
#### Higaisa · G0126

`relationship--4113afe0-e84a-44ba-9180-3033de06d72e` @ 2026-07-31T18:47:56.447Z · report passage.

Subject revision · `intrusion-set--54dfec3e-6464-4f74-9d69-b7c817b7e5a3` @ 2026-07-31T18:47:55.735Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **Software-mediated read** (catalog and report). Higaisa used a function to gather current time. Its value source and time standard are unspecified.

**Zscaler Higaisa 2020** · passage supported. Singh, S. Singh, A. (2020, June 11). The Return on the Higaisa APT. Retrieved March 2, 2021.

Citation `relationship--4113afe0-e84a-44ba-9180-3033de06d72e@2026-07-31T18:47:56.447Z/external_references/0` · 1 description marker(s).

Identity · close title transcription. Observed title · Return of the Higaisa APT \| Zscaler Blog.

333 parsed blocks · 1 topical · 1 selected for contextual review.
[Cited source](<https://www.zscaler.com/blogs/security-research/return-higaisa-apt>) · [Returned location](<https://www.zscaler.com/blogs/security-research/return-higaisa-apt>) · HTTP 200 · 2026-12-10T18:24:55.542289+00:00.
Edition SHA-256 · `6b9d277a196beb84467b73343f11a531d7b7fc067124216d164cea5bb464de7a`.

**Source reports** · The report on Higaisa describes its FakeTLS component retrieving the current time.
MC warrant · partial · [T1124-clock](#T1124-clock) · elements m. The claim is limited to the identified component. The resulting reading is not shown.
Passage · /html[1]/body[1]/div[1]/div[1]/div[1]/main[1]/div[1]/div[9]/div[1]/div[1]/div[1]/div[1]/div[1]/div[1]/ul[12]/li[1] · normalized characters [0, 36) · `607ddcc75ee7d7c6dccc30f6` · parser atlas-html-blocks/1 · block SHA-256 `01a19470d62d5c95408dada9bf75d2a198daba2bd9c64ae3ec55bb93c6903767`.

<a id="relationship--d060e004-9eb7-425e-924c-0555fa80e083"></a>
#### HOPLIGHT · S0376

`relationship--d060e004-9eb7-425e-924c-0555fa80e083` @ 2026-04-29T14:23:06.211Z · report passage.

Subject revision · `malware--454fe82d-6fd2-4ac6-91ab-28a33fe01369` @ 2025-10-22T02:57:05.402Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **Interface unspecified** (catalog and report). HOPLIGHT is described as observed collecting time from victim machines. The row does not include the underlying observation.

**US-CERT HOPLIGHT Apr 2019** · passage supported. US-CERT. (2019, April 10). MAR-10135536-8 – North Korean Trojan: HOPLIGHT. Retrieved April 19, 2019.

Citation `relationship--d060e004-9eb7-425e-924c-0555fa80e083@2026-04-29T14:23:06.211Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · MAR-10135536-8 – North Korean Trojan: HOPLIGHT \| CISA.

8 parsed blocks · 1 topical · 1 selected for contextual review.
[Cited source](<https://www.us-cert.gov/ncas/analysis-reports/AR19-100A>) · [Returned location](<https://www.cisa.gov/news-events/analysis-reports/ar19-100a>) · HTTP 200 · 2026-12-10T18:24:55.622853+00:00.
Edition SHA-256 · `0e27d31f05dbbd7e3c476e3372c0dad2f680520b333ad08f7c6b57b678784207`.

**Source reports** · The HOPLIGHT advisory includes system time among the host fields the malware can collect.
MC warrant · supported · [T1124-clock](#T1124-clock) · elements m, Q. The advisory describes capability rather than one measured host event.
Passage · /html[1]/body[1]/div[2]/div[1]/main[1]/div[2]/div[1]/div[2]/div[1]/div[1]/div[1]/table[1]/tbody[1]/tr[1] · normalized characters [6391, 7021) · `d2323fff38b6405ce6ff3ab4` · parser atlas-html-blocks/1 · block SHA-256 `e9bb4ad3565760cd16bc7a7f71824257aa3f0764c7724b431b7b539ef524facc`.

<a id="relationship--e0292b89-50c2-4b62-8471-6a1b27dc7fc3"></a>
#### InvisiMole · S0260

`relationship--e0292b89-50c2-4b62-8471-6a1b27dc7fc3` @ 2026-04-29T14:23:06.231Z · report passage.

Subject revision · `malware--47afe41c-4c08-485e-b062-c3bd209a1cce` @ 2025-04-25T14:43:10.665Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **Local time** (catalog and report). InvisiMole gathers local system time. No zone setting or location inference is asserted in the relationship.
- [T1124-transfer](#T1124-transfer) · **The InvisiMole analysis says a request from its RC2FM module carries a timestamp alongside a device identifier.** (report). The InvisiMole analysis says a request from its RC2FM module carries a timestamp alongside a device identifier.

**ESET InvisiMole June 2018** · passage supported. Hromcová, Z. (2018, June 07). InvisiMole: Surprisingly equipped spyware, undercover since 2013. Retrieved July 10, 2018.

Citation `relationship--e0292b89-50c2-4b62-8471-6a1b27dc7fc3@2026-04-29T14:23:06.231Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · InvisiMole spyware hunting for secrets while staying deep in the shadows.

107 parsed blocks · 5 topical · 4 selected for contextual review.
[Cited source](<https://www.welivesecurity.com/2018/06/07/invisimole-equipped-spyware-undercover/>) · [Returned location](<https://www.eset.com/blog/en/research/invisimole-equipped-spyware-undercover/>) · HTTP 200 · 2026-12-10T18:24:55.730839+00:00.
Edition SHA-256 · `46630c1164d828d55767d13f2ed8b0849757723a7d97046ceb3e746a809bcbbd`.

**Source reports** · The InvisiMole analysis says a request from its RC2FM module carries a timestamp alongside a device identifier.
MC warrant · supported · [T1124-transfer](#T1124-transfer) · elements m, Q. A timestamp in the request does not by itself identify the local clock source.
Passage · /html[1]/body[1]/div[1]/div[1]/div[1]/div[1]/div[1]/div[2]/p[25] · normalized characters [0, 346) · `27ec679cb0bd3f84fed3cbbf` · parser atlas-html-blocks/1 · block SHA-256 `9b89ea07a83c9ed1da9fd10e4b09ac358fa6be6c22d9c82ccdaae3c50e370f51`.

**ESET InvisiMole June 2020** · passage supported. Hromcova, Z. and Cherpanov, A. (2020, June). INVISIMOLE: THE HIDDEN PART OF THE STORY. Retrieved July 16, 2020.

Citation `relationship--e0292b89-50c2-4b62-8471-6a1b27dc7fc3@2026-04-29T14:23:06.231Z/external_references/1` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · ESET Research white papers TLP: WHITE INVISIMOLE: THE HIDDEN PART OF THE STORY UNEARTHING INVISIMOLE’S ESPIONAGE TOOLSET AND STRATEGIC COOPERATIONS Authors: Zuzana Hromcová Anton C.

764 parsed blocks · 4 topical · 4 selected for contextual review.
[Cited source](<https://www.welivesecurity.com/wp-content/uploads/2020/06/ESET_InvisiMole.pdf>) · [Returned location](<https://web-assets.esetstatic.com/wls/2020/06/ESET_InvisiMole.pdf>) · HTTP 200 · 2026-12-10T18:24:55.732475+00:00.
Edition SHA-256 · `efbc2ab8e6467f4414c7a55f5fe1cf10484aedf354f5e8eb943fe4cf87d26eea`.

**Source reports** · The InvisiMole report's technique appendix says the software can collect a timestamp from the victim system.
MC warrant · partial · [T1124-clock](#T1124-clock) · elements m, Q. The appendix is a publisher classification and supplies no independent event or named clock interface.
Passage · page 57, paragraph 17 · normalized characters [0, 91) · `47815f1cc87ee8e555e06a52` · parser atlas-pdf-native/1 · block SHA-256 `7385e32c9087694005eea795ae59b221ea1013ee438675c6571436c5e574eadb`.

<a id="relationship--c2150a18-b5ef-4c79-84ea-b6f71b33ac5b"></a>
#### IOControl · S9046

`relationship--c2150a18-b5ef-4c79-84ea-b6f71b33ac5b` @ 2026-10-08T22:20:54.930Z · catalog only.

Subject revision · `malware--bcd0f2cd-0b21-4109-8310-8a90be320514` @ 2026-10-20T15:22:51.476Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **System utility** (catalog). IOControl is linked to system date and time returned through a utility.
- [T1124-zone](#T1124-zone) · **Configuration utility** (catalog). A separately named zone utility indicates inspection of zone information. The actual value is unspecified.

**Claroty-IOCONTROL** · attribution or scope challenged. Claroty Team82. (2024, December 10). Inside a New OT/IoT Cyberweapon: IOCONTROL. Retrieved September 2, 2026.

Citation `relationship--c2150a18-b5ef-4c79-84ea-b6f71b33ac5b@2026-10-08T22:20:54.930Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · Inside a New OT/IoT Cyberweapon: IOCONTROL \| Claroty.

213 parsed blocks · 1 topical · 1 selected for contextual review.
[Cited source](<https://claroty.com/team82/research/inside-a-new-ot-iot-cyber-weapon-iocontrol>) · [Returned location](<https://claroty.com/team82/research/inside-a-new-ot-iot-cyber-weapon-iocontrol>) · HTTP 200 · 2026-12-10T18:24:55.977713+00:00.
Edition SHA-256 · `b86aa8926f1a96392f339c1bbff5790bea6e30bbc249a099ab1c8343306f77f0`.

**Scope challenge** · The recovered IOCONTROL table entry names a zone field in a configuration. A field label does not establish that local zone configuration was read at runtime.

**Armis-IOCONTROL** · unavailable. Michael Freeman. (2024, December 16). IOControl Malware: What's New, What's Not?. Retrieved September 2, 2026.

Citation `relationship--c2150a18-b5ef-4c79-84ea-b6f71b33ac5b@2026-10-08T22:20:54.930Z/external_references/1` · 1 description marker(s).

Identity · HTTP 403. Observed title · —.

0 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://www.armis.com/blog/iocontrol-malware-whats-new-whats-not/>) · [Returned location](<https://www.armis.com/blog/iocontrol-malware-whats-new-whats-not/>) · HTTP 403 · 2026-12-10T18:24:56.036879+00:00.

<a id="relationship--0f38f2dd-e2cf-4571-bb6c-065e50412bac"></a>
#### KEYPLUG · S1051

`relationship--0f38f2dd-e2cf-4571-bb6c-065e50412bac` @ 2026-04-29T14:23:05.924Z · catalog only.

Subject revision · `malware--6c575670-d14c-4c7f-9b9d-fd1b363e255d` @ 2024-04-11T01:46:20.169Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-elapsed](#T1124-elapsed) · **Tick counter** (catalog). KEYPLUG's current tick count is a relative counter. The word current does not turn that reading into a wall-clock instant.

**Mandiant APT41** · identity open. Rufus Brown, Van Ta, Douglas Bienstock, Geoff Ackerman, John Wolfram. (2022, March 8). Does This Look Infected? A Summary of APT41 Targeting U.S. State Governments. Retrieved July 8, 2022.

Citation `relationship--0f38f2dd-e2cf-4571-bb6c-065e50412bac@2026-04-29T14:23:05.924Z/external_references/0` · 1 description marker(s).

Identity · observed title differs from bibliography. Observed title · Mandiant Cybersecurity Consulting \| Google Cloud.

847 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://www.mandiant.com/resources/apt41-us-state-governments>) · [Returned location](<https://cloud.google.com/security/mandiant>) · HTTP 200 · 2026-12-10T18:24:56.368710+00:00.
Edition SHA-256 · `50c29232f826ed86335f0007be74e9c13cdd74a3a5f0af3cac0eccc8199a23ab`.

<a id="relationship--ff10ec5e-5a02-4425-be2a-5e65325a94ee"></a>
#### Kimsuky · G0094

`relationship--ff10ec5e-5a02-4425-be2a-5e65325a94ee` @ 2026-07-31T20:48:25.699Z · catalog only.

Subject revision · `intrusion-set--0ec2f388-bf0f-4b5c-97b1-fc736d26c25f` @ 2026-07-31T20:48:24.117Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **Scripting interface** (catalog). Kimsuky used a scripting interface to gather device time. This varies the retrieval route while preserving the immediate result.

**Aryaka Kimsuky July 2025** · no topic match in parsed blocks. Varadharajan Krishnasamy, Aditya K Sood. (2025, July 29). From Reconnaissance  to Control: The Operational Blueprint of Kimsuky APT  for Cyber Espionage. Retrieved April 18, 2026.

Citation `relationship--ff10ec5e-5a02-4425-be2a-5e65325a94ee@2026-07-31T20:48:25.699Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · From Reconnaissance to Control The Operational Blueprint of Kimsuky APT for Cyber Espionage Aryaka Threat Research Lab Varadharajan Krishnasamy and Aditya K Sood © COPYRIGHT 2015-2.

163 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://www.aryaka.com/docs/reports/aryaka-kimsuky-apt-operational-blueprint.pdf>) · [Returned location](<https://www.aryaka.com/docs/reports/aryaka-kimsuky-apt-operational-blueprint.pdf>) · HTTP 200 · 2026-12-10T18:24:56.415842+00:00.
Edition SHA-256 · `1ad22ee1151219554274486512ddf34d0cd5d86ef6b34de80022936178781c67`.

<a id="relationship--d0327dce-ca02-48ba-8830-85fcc574113c"></a>
#### Lazarus Group · G0032

`relationship--d0327dce-ca02-48ba-8830-85fcc574113c` @ 2026-07-31T20:48:47.174Z · catalog only.

Subject revision · `intrusion-set--c93fccb1-e8e8-42cf-ae33-2ad1d183913a` @ 2026-07-31T20:48:46.106Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **Software-mediated read** (catalog). A Lazarus Group implant is described as able to obtain system time.
- [T1124-transfer](#T1124-transfer) · **Time carried with data** (catalog). The same capability description includes sending that time to another system. No delivery acknowledgment is reported.

**McAfee GhostSecret** · unavailable. Sherstobitoff, R., Malhotra, A. (2018, April 24). Analyzing Operation GhostSecret: Attack Seeks to Steal Data Worldwide. Retrieved May 16, 2018.

Citation `relationship--d0327dce-ca02-48ba-8830-85fcc574113c@2026-07-31T20:48:47.174Z/external_references/0` · 1 description marker(s).

Identity · redirect outside bibliography/publisher HTTPS scope. Observed title · —.

0 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://securingtomorrow.mcafee.com/mcafee-labs/analyzing-operation-ghostsecret-attack-seeks-to-steal-data-worldwide/>) · [Returned location](<https://securingtomorrow.mcafee.com/mcafee-labs/analyzing-operation-ghostsecret-attack-seeks-to-steal-data-worldwide/>) · HTTP 301 · 2026-12-10T18:24:56.629900+00:00.

<a id="relationship--81b91e10-b98a-4064-995b-b48aa8ccc897"></a>
#### LODEINFO · S9020

`relationship--81b91e10-b98a-4064-995b-b48aa8ccc897` @ 2026-04-29T14:23:06.103Z · report passage.

Subject revision · `malware--7908f855-5b5b-4d6a-acbc-af6b45ec27ad` @ 2026-05-12T15:12:00.735Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **Current time value** (catalog). LODEINFO can capture system time. The subsequent send is described as its purpose.
- [T1124-transfer](#T1124-transfer) · **The LODEINFO analysis says the analyzed backdoor sends current time with its initial machine-information report.** (report). The LODEINFO analysis says the analyzed backdoor sends current time with its initial machine-information report.

Alternatives · A transfer becomes attributable if the source establishes an output or actual sending capability beyond intended use.

**Kaspersky LODEINFO Part II OCT 2022** · passage supported. Ishimaru, S. (2022, October 31). APT10: Tracking down LODEINFO 2022, part II. Retrieved April 17, 2026.

Citation `relationship--81b91e10-b98a-4064-995b-b48aa8ccc897@2026-04-29T14:23:06.103Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · APT10: Tracking down LODEINFO 2022, part II \| Securelist.

204 parsed blocks · 2 topical · 2 selected for contextual review.
[Cited source](<https://securelist.com/apt10-tracking-down-lodeinfo-2022-part-ii/107745/>) · [Returned location](<https://securelist.com/apt10-tracking-down-lodeinfo-2022-part-ii/107745/>) · HTTP 200 · 2026-12-10T18:24:56.671386+00:00.
Edition SHA-256 · `1703f475fda5e9a11f3efd43f885e29421b242c0d4ce3c5a9f6b0d3b625d7e67`.

**Source reports** · The LODEINFO analysis says the analyzed backdoor sends current time with its initial machine-information report.
MC warrant · supported · [T1124-transfer](#T1124-transfer) · elements m, Q. This directly supports inclusion in the report. The source does not show the receiver accepting a specific value.
Passage · /html[1]/body[1]/main[1]/section[2]/div[1]/article[1]/div[1]/div[1]/div[2]/div[1]/div[1]/div[2]/div[1]/p[6] · normalized characters [0, 417) · `2498ef7c5eed7068acc7c229` · parser atlas-html-blocks/1 · block SHA-256 `5bc82fa5e471dec8c37085da5b94e8e6688b0c8be82756e122572b10d53db5cf`.

<a id="relationship--d4d8ec73-d3ac-481d-81f7-5066bf4e9579"></a>
#### Medusa Ransomware · S1244

`relationship--d4d8ec73-d3ac-481d-81f7-5066bf4e9579` @ 2026-04-29T14:23:06.216Z · catalog only.

Subject revision · `malware--28d93902-30e7-4436-8885-6d312c51c9a3` @ 2025-10-21T14:58:41.162Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-elapsed](#T1124-elapsed) · **Tick counter** (catalog). Medusa Ransomware's named counter is explicitly interpreted as device uptime by ATT&amp;CK.

**Security Scorecard Medusa Ransomware January 2024** · no topic match in parsed blocks. Vlad Pasca. (2024, January 1). A Deep Dive into Medusa Ransomware. Retrieved October 15, 2025.

Citation `relationship--d4d8ec73-d3ac-481d-81f7-5066bf4e9579@2026-04-29T14:23:06.216Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · A Deep Dive into Medusa Ransomware Prepared by: Vlad Pasca, Senior Malware &amp; Threat Analyst SecurityScorecard.com info@securityscorecard.com Tower 49 12 E 49th Street Suite 15-001 .

127 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://securityscorecard.com/wp-content/uploads/2024/01/deep-dive-into-medusa-ransomware.pdf>) · [Returned location](<https://securityscorecard.com/wp-content/uploads/2024/01/deep-dive-into-medusa-ransomware.pdf>) · HTTP 200 · 2026-12-10T18:24:57.137243+00:00.
Edition SHA-256 · `bfaec29cdf91dd3a2641c5180a4d09da9217b8efc48042eb5add780e03d4f18d`.

<a id="relationship--4a990ccb-7004-43b8-9328-37668e1a3b6d"></a>
#### Metamorfo · S0455

`relationship--4a990ccb-7004-43b8-9328-37668e1a3b6d` @ 2026-04-29T14:23:06.027Z · catalog only.

Subject revision · `malware--81c57a96-fc8c-4f91-af8e-63e24c2927c2` @ 2024-04-11T00:44:30.028Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **Scripting interface** (catalog). Metamorfo gets system time through a scripting language. The entry does not claim that a new clock or date is produced.

**Medium Metamorfo Apr 2020** · unavailable. Erlich, C. (2020, April 3). The Avast Abuser: Metamorfo Banking Malware Hides By Abusing Avast Executable. Retrieved May 26, 2020.

Citation `relationship--4a990ccb-7004-43b8-9328-37668e1a3b6d@2026-04-29T14:23:06.027Z/external_references/0` · 1 description marker(s).

Identity · HTTP 403. Observed title · —.

0 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://medium.com/@chenerlich/the-avast-abuser-metamorfo-banking-malware-hides-by-abusing-avast-executable-ac9b8b392767>) · [Returned location](<https://medium.com/@chenerlich/the-avast-abuser-metamorfo-banking-malware-hides-by-abusing-avast-executable-ac9b8b392767>) · HTTP 403 · 2026-12-10T18:24:57.145371+00:00.

<a id="relationship--6308284a-ac28-4943-b15f-368da34c01aa"></a>
#### Mini Shai-Hulud · S9043

`relationship--6308284a-ac28-4943-b15f-368da34c01aa` @ 2026-07-29T21:02:47.394Z · report passage.

Subject revision · `malware--7f211b2e-c008-4cac-9ea8-29bd7edd50a4` @ 2026-07-31T02:40:12.281Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-zone](#T1124-zone) · **Configuration and data-file inspection** (catalog and report). Mini Shai-Hulud queries zone configuration and zone data alongside locale. These provide location-related inputs, with different evidential roles.

Alternatives · A location determination is a further interpretation. A configured zone alone cannot establish the machine's physical location.

**Hunt.io TeamPCP Toolkit MAY 2026** · passage supported. Hunt.io. (2026, May 14). How TeamPCP's Python Toolkit Survives a C2 Takedown: FIRESCALE, GitHub, and the Victim's Own Account. Retrieved July 16, 2026.

Citation `relationship--6308284a-ac28-4943-b15f-368da34c01aa@2026-07-29T21:02:47.394Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · How TeamPCP's Python Toolkit Survives a C2 Takedown: FIRESCALE, GitHub, and the Victim's Own Account.

514 parsed blocks · 2 topical · 2 selected for contextual review.
[Cited source](<https://hunt.io/blog/teampcp-python-toolkit-firescale-github-c2-takedown>) · [Returned location](<https://hunt.io/blog/teampcp-python-toolkit-firescale-github-c2-takedown>) · HTTP 200 · 2026-12-10T18:24:57.155837+00:00.
Edition SHA-256 · `6941e56d5f6427c6ffb985f4a3af8d80b256327025cb04ca45653a5ffde26046`.

**Source reports** · The Mini Shai-Hulud campaign analysis describes a component that examines zone configuration together with locale information.
MC warrant · partial · [T1124-zone](#T1124-zone) · elements m. This concerns one component. A configured zone cannot prove physical location.
Passage · /html[1]/body[1]/div[1]/div[1]/div[2]/div[2]/div[1]/div[1]/div[2]/div[2]/div[1]/p[58] · normalized characters [76, 351) · `16cad545e23f504d019f14b5` · parser atlas-html-blocks/1 · block SHA-256 `c496c91deac737dd7f3813cd80149e0ea9da51fab9549a09d21b7137202efb4c`.

**Phoenix TeamPCP 20 MAY 2026** · passage supported. Webb, M. (2026, May 20). TeamPCP Wave Four: GitHub Breach via Poisoned VS Code Extension, durabletask PyPI Worm, and ~4,000 Internal Repositories Exfiltrated. Retrieved July 16, 2026.

Citation `relationship--6308284a-ac28-4943-b15f-368da34c01aa@2026-07-29T21:02:47.394Z/external_references/1` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · TeamPCP Breaches GitHub via VS Code Extension and durabletask Worm.

316 parsed blocks · 1 topical · 1 selected for contextual review.
[Cited source](<https://phoenix.security/teampcp-github-breach-durabletask-pypi-supply-chain-wave-four-2026/>) · [Returned location](<https://phoenix.security/teampcp-github-breach-durabletask-pypi-supply-chain-wave-four-2026/>) · HTTP 200 · 2026-12-10T18:24:57.304977+00:00.
Edition SHA-256 · `d8edc142b9ac21c413c8f7ecf35cfd95c2c72072a2a045d351433902d50e9f70`.

**Source reports** · The report describes a component of the Mini Shai-Hulud campaign examining host zone and locale settings as regional indicators.
MC warrant · partial · [T1124-zone](#T1124-zone) · elements m. This identifies the inputs considered. The passage supplies no actual zone, independent geolocation or case-specific outcome.
Passage · /html[1]/body[1]/div[1]/section[2]/div[1]/div[1]/div[1]/section[1]/div[1]/div[1]/div[1]/div[1]/div[1]/p[44] · normalized characters [0, 440) · `04153ff555a759258cbf124b` · parser atlas-html-blocks/1 · block SHA-256 `314dd21a9a41031b046bdd04d0a61dd96b8f15520b583737bcb05e37efe07e97`.

<a id="relationship--77c63e89-71fe-47e3-babb-13e7722932ad"></a>
#### MoonWind · S0149

`relationship--77c63e89-71fe-47e3-babb-13e7722932ad` @ 2026-04-29T14:23:06.089Z · report passage.

Subject revision · `malware--9ea525fa-b0a9-4dde-84f2-bcea0137b3c1` @ 2025-04-25T14:44:13.834Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **Interface unspecified** (catalog and report). MoonWind obtains the victim's current time. The catalog supplies neither a comparison criterion nor an interval.

**Palo Alto MoonWind March 2017** · passage supported. Miller-Osborn, J. and Grunzweig, J.. (2017, March 30). Trochilus and New MoonWind RATs Used In Attack Against Thai Organizations. Retrieved March 30, 2017.

Citation `relationship--77c63e89-71fe-47e3-babb-13e7722932ad@2026-04-29T14:23:06.089Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · Trochilus and New MoonWind RATs Used In Attack Against Thai Organizations.

199 parsed blocks · 1 topical · 1 selected for contextual review.
[Cited source](<http://researchcenter.paloaltonetworks.com/2017/03/unit42-trochilus-rat-new-moonwind-rat-used-attack-thai-utility-organizations/>) · [Returned location](<https://unit42.paloaltonetworks.com/unit42-trochilus-rat-new-moonwind-rat-used-attack-thai-utility-organizations/>) · HTTP 200 · 2026-12-10T18:24:57.332478+00:00.
Edition SHA-256 · `d5103766b0ddeb54464806daeedc6b06e81a221baec7ab6e9b34d2e3c8adfc41`.

**Source reports** · The MoonWind analysis lists current time as one of the victim fields the malware collects.
MC warrant · supported · [T1124-clock](#T1124-clock) · elements Q. Subject and collection action are established by the MoonWind section and the introduction to the list. Clock source is unspecified.
Passage · /html[1]/body[1]/main[1]/section[2]/div[1]/div[1]/div[1]/div[1]/div[1]/ul[2]/li[5] · normalized characters [0, 12) · `0fdd84cfb8a0c2f6de2243e3` · parser atlas-html-blocks/1 · block SHA-256 `06dafda7802b6be989948770b31c934bf86812482333e3d84d57855a7b6cd17e`.

<a id="relationship--12455fe5-42dd-420e-839e-8a96886488f7"></a>
#### Net · S0039

`relationship--12455fe5-42dd-420e-839e-8a96886488f7` @ 2026-04-29T14:23:05.929Z · report passage.

Subject revision · `tool--03342581-f790-4f03-ba41-e82e67392e23` @ 2026-05-12T15:12:00.740Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **System utility** (catalog). Net supports a local system-time query.
- [T1124-remote](#T1124-remote) · **Network time query** (catalog and report). Net also supports reading a remote system time. This route requires an accessible remote authority.

Catalog qualification · The two capabilities are alternatives. The relationship describes no individual run.

**TechNet Net Time** · passage supported. Microsoft. (n.d.). Net time. Retrieved November 25, 2016.

Citation `relationship--12455fe5-42dd-420e-839e-8a96886488f7@2026-04-29T14:23:05.929Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · Net time \| Microsoft Learn.

24 parsed blocks · 1 topical · 2 selected for contextual review.
[Cited source](<https://technet.microsoft.com/bb490716.aspx>) · [Returned location](<https://learn.microsoft.com/en-us/previous-versions/windows/it-pro/windows-xp/bb490716(v=technet.10)?redirectedfrom=MSDN>) · HTTP 200 · 2026-12-10T18:24:57.343511+00:00.
Edition SHA-256 · `877fab7eb14ed95a23315fa0a84191c54ed8b2d6fd2d2b5d8de6dfaaa253e5af`.

**Scope challenge** · Microsoft's selected parameter description identifies a time authority used for synchronization. It supplies no observation of a particular local or remote time lookup.

**Source reports** · The software reference describes a display capability for time supplied by another computer or domain.
MC warrant · supported · [T1124-remote](#T1124-remote) · elements m, Q. This documents a tool capability. It does not establish a remote lookup, returned value or invocation mode in either actor report.
Passage · /html[1]/body[1]/main[1]/div[3]/div[1]/div[6]/p[1] · normalized characters [0, 158) · `4f33e9c0ef05141d0e446e3c` · parser atlas-html-blocks/1 · block SHA-256 `834024e72c832ba4379d269fd534d87c9be86c4fa80b9003ff187425eed7a78a`.

<a id="relationship--8fe98ea7-6bdc-4584-8020-f6668a402a70"></a>
#### Nightdoor · S1147

`relationship--8fe98ea7-6bdc-4584-8020-f6668a402a70` @ 2026-04-29T14:23:06.121Z · report passage.

Subject revision · `malware--51f78dfc-52f9-424e-8753-bb4246188313` @ 2025-10-21T23:09:37.402Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **Local time** (catalog and report). Nightdoor can identify system local time information. The result is described without a separate configuration field.

**ESET EvasivePanda 2024** · passage supported. Ahn Ho, Facundo Muñoz, &amp; Marc-Etienne M.Léveillé. (2024, March 7). Evasive Panda leverages Monlam Festival to target Tibetans. Retrieved July 25, 2024.

Citation `relationship--8fe98ea7-6bdc-4584-8020-f6668a402a70@2026-04-29T14:23:06.121Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · Evasive Panda leverages Monlam Festival to target Tibetans.

154 parsed blocks · 2 topical · 2 selected for contextual review.
[Cited source](<https://www.welivesecurity.com/en/eset-research/evasive-panda-leverages-monlam-festival-target-tibetans/>) · [Returned location](<https://www.eset.com/blog/en/research/evasive-panda-leverages-monlam-festival-target-tibetans/>) · HTTP 200 · 2026-12-10T18:24:57.358682+00:00.
Edition SHA-256 · `9b972e72ec79957bbfecfd7fff8b419af8b710a4785afa5ab71ce8a857ca3c0a`.

**Source reports** · The Nightdoor section of ESET's report lists local time among the host fields gathered by the backdoor.
MC warrant · supported · [T1124-clock](#T1124-clock) · elements m, Q. This is a capability table. It supplies no local-time reading or measurement precision.
Passage · /html[1]/body[1]/div[1]/div[1]/div[1]/div[1]/div[1]/div[2]/p[65] · normalized characters [61, 691) · `7f788a09ef4c95ca3a20ad82` · parser atlas-html-blocks/1 · block SHA-256 `6f19e54a36ea8e5ab7e77d792252891ea641a90f43c6b59014276dbb14be976b`.

<a id="relationship--4d9b9464-1ade-45e9-9d7b-1c4c967abd81"></a>
#### NOKKI · S0353

`relationship--4d9b9464-1ade-45e9-9d7b-1c4c967abd81` @ 2026-04-29T14:23:06.031Z · catalog only.

Subject revision · `malware--071d5d65-83ec-4a55-acfa-be7d5f28ba9a` @ 2025-10-22T03:14:37.092Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **Host timestamp** (catalog). NOKKI can collect the machine's current timestamp. Precision, epoch and transport are unstated.

**Unit 42 NOKKI Sept 2018** · attribution or scope challenged. Grunzweig, J., Lee, B. (2018, September 27). New KONNI Malware attacking Eurasia and Southeast Asia. Retrieved November 5, 2018.

Citation `relationship--4d9b9464-1ade-45e9-9d7b-1c4c967abd81@2026-04-29T14:23:06.031Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · New KONNI Malware attacking Eurasia and Southeast Asia.

266 parsed blocks · 5 topical · 4 selected for contextual review.
[Cited source](<https://researchcenter.paloaltonetworks.com/2018/09/unit42-new-konni-malware-attacking-eurasia-southeast-asia/>) · [Returned location](<https://unit42.paloaltonetworks.com/unit42-new-konni-malware-attacking-eurasia-southeast-asia/>) · HTTP 200 · 2026-12-10T18:24:57.459120+00:00.
Edition SHA-256 · `8c46e1fb93f5e6d94d7c1fb5a86cd782ec2c9c631869fb65708ca5cbb6f43dfd`.

**Scope challenge** · The selected NOKKI report passages list build timestamps for samples. Those are metadata about binaries, not evidence that the samples retrieved a victim clock.

<a id="relationship--e6f9ae1e-7002-4c62-be60-f45eca42061e"></a>
#### Okrum · S0439

`relationship--e6f9ae1e-7002-4c62-be60-f45eca42061e` @ 2026-04-29T14:23:06.239Z · report passage.

Subject revision · `malware--4b6ec280-7bbb-48ff-ae59-b189520ebe83` @ 2025-04-25T14:43:14.113Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **Date and time value** (catalog and report). Okrum's claimed capability yields host date and time. The entry names neither a remote source nor a comparison.

**ESET Okrum July 2019** · passage supported. Hromcova, Z. (2019, July). OKRUM AND KETRICAN: AN OVERVIEW OF RECENT KE3CHANG GROUP ACTIVITY. Retrieved May 6, 2020.

Citation `relationship--e6f9ae1e-7002-4c62-be60-f45eca42061e@2026-04-29T14:23:06.239Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · ESET Research white papers TLP: WHITE OKRUM AND KETRICAN: AN OVERVIEW OF RECENT KE3CHANG GROUP ACTIVITY Author: Zuzana Hromcová.

296 parsed blocks · 11 topical · 4 selected for contextual review.
[Cited source](<https://www.welivesecurity.com/wp-content/uploads/2019/07/ESET_Okrum_and_Ketrican.pdf>) · [Returned location](<https://web-assets.esetstatic.com/wls/2019/07/ESET_Okrum_and_Ketrican.pdf>) · HTTP 200 · 2026-12-10T18:24:57.588664+00:00.
Edition SHA-256 · `84bacfff2b5a3ba07f036ba45a3a394c4969a7c691e5fbf1a981e3379095be91`.

**Source reports** · ESET's Okrum technique appendix says the software can obtain the host's date and time.
MC warrant · partial · [T1124-clock](#T1124-clock) · elements m, Q. This publisher-authored classification supports the capability at catalog granularity. It gives no execution trace.
Passage · page 23, paragraph 16 · normalized characters [0, 89) · `55d6a9c5d2e5558f570915ae` · parser atlas-pdf-native/1 · block SHA-256 `08e9111997f6d856f5c23123403f436e44a1f17f0f74c489a70059d886e05a7e`.

<a id="relationship--db4fbefd-e9ed-495a-89af-67c4b6780508"></a>
#### OopsIE · S0264

`relationship--db4fbefd-e9ed-495a-89af-67c4b6780508` @ 2026-04-29T14:23:06.225Z · report passage.

Subject revision · `malware--8e101fdd-9f7f-4916-bb04-6bd9e94c129c` @ 2025-04-25T14:44:01.012Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-decision](#T1124-decision) · **Zone-configuration comparison** (catalog and report). OopsIE checks for a particular daylight setting and region. The predicates concern configuration, not the actual physical location.

Alternatives · A complete zone value would require independent evidence that it is returned.

**Unit 42 OilRig Sept 2018** · passage supported. Falcone, R., et al. (2018, September 04). OilRig Targets a Middle Eastern Government and Adds Evasion Techniques to OopsIE. Retrieved September 24, 2018.

Citation `relationship--db4fbefd-e9ed-495a-89af-67c4b6780508@2026-04-29T14:23:06.225Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · OilRig targets a Middle Eastern Government and Adds Evasion Techniques to OopsIE.

91 parsed blocks · 3 topical · 3 selected for contextual review.
[Cited source](<https://researchcenter.paloaltonetworks.com/2018/09/unit42-oilrig-targets-middle-eastern-government-adds-evasion-techniques-oopsie/>) · [Returned location](<https://unit42.paloaltonetworks.com/unit42-oilrig-targets-middle-eastern-government-adds-evasion-techniques-oopsie/>) · HTTP 200 · 2026-12-10T18:24:57.677174+00:00.
Edition SHA-256 · `3a3aa75cc25480234ac8e6ea1aa77f0f8ec8c6b75ebc3909470fffc7cf258b72`.

**Source reports** · Unit 42 describes OopsIE testing a configured daylight-time name against a set of zone names.
MC warrant · supported · [T1124-decision](#T1124-decision) · elements m. This supports a configuration predicate. It cannot establish an endpoint's location.
Passage · /html[1]/body[1]/main[1]/section[2]/div[1]/div[1]/div[1]/div[1]/div[1]/table[1]/tbody[1]/tr[10] · normalized characters [0, 272) · `4659406e3466eca4e7ab22ff` · parser atlas-html-blocks/1 · block SHA-256 `37bbffa37ea3674a50656589d7a6296e567b41fa8a883fe4d0f03298d9e1bd06`.

<a id="relationship--23c72a20-1982-4207-9905-d3aa45f94c23"></a>
#### Operation CuckooBees · C0012

`relationship--23c72a20-1982-4207-9905-d3aa45f94c23` @ 2026-07-31T18:47:28.196Z · report passage.

Subject revision · `campaign--93c23946-49af-41f4-ac03-40f9ffc7419b` @ 2026-07-31T18:47:27.459Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.


Catalog qualification · The campaign row places the use of a multi-purpose time utility within reconnaissance. It does not identify its time authority or a returned value. The Net software row describes the possible local and remote capabilities.

Alternatives · The separately cited Microsoft Net reference describes a remote display mode when the utility is invoked without parameters. The actor entry could be abbreviating the invocation. The selected authority and actual output remain unobserved.

**Cybereason OperationCuckooBees May 2022** · identity open. Cybereason Nocturnus. (2022, May 4). Operation CuckooBees: Deep-Dive into Stealthy Winnti Techniques. Retrieved September 22, 2022.

Citation `relationship--23c72a20-1982-4207-9905-d3aa45f94c23@2026-07-31T18:47:28.196Z/external_references/0` · 1 description marker(s).

Identity · observed title differs from bibliography. Observed title · LevelBlue Blog.

87 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://www.cybereason.com/blog/operation-cuckoobees-deep-dive-into-stealthy-winnti-techniques>) · [Returned location](<https://www.levelblue.com/blogs/levelblue-blog>) · HTTP 200 · 2026-12-10T18:24:57.726065+00:00.
Edition SHA-256 · `509b15fde49ed5203538bb572db949e583a1155ad2d85c25aef0ea4581863c8a`.

**Additional recovery attempt** · [Requested edition](<https://www.cybereason.com/blog/operation-cuckoobees-deep-dive-into-stealthy-winnti-techniques?hs_amp=true>) · [Redirect destination](<https://www.levelblue.com/>). The supplied AMP URL redirected to the LevelBlue site root. It did not yield an identifiable report in this acquisition.

**Alternate edition · dated Internet Archive capture** · Internet Archive indexes this dated capture under the exact cited URL. The recovered article matches the bibliography title, credits Cybereason Nocturnus and displays the original May 4, 2022 publication date. The edition digest addresses the HTML served by archive replay. Archive capture 2022-06-06T11:54:17Z. Retrieved 2026-12-10T18:33:57.407118+00:00 (HTTP 200).
[Publisher location](<https://web.archive.org/web/20220606115417/https://www.cybereason.com/blog/operation-cuckoobees-deep-dive-into-stealthy-winnti-techniques>) · edition `76c45cc51f3b1a445c431e7e870f4945b7a603baeb16215cd41dab7da6bb99c6` · /html[1]/body[1]/div[2]/div[1]/div[1]/div[1]/div[1]/div[1]/div[1]/div[2]/div[1]/span[1]/table[3]/tbody[1]/tr[10], [0, 32).
Source reports · Cybereason’s report lists a system-time discovery query among the reconnaissance activities attributed to Operation CuckooBees. The report associates a query with the operation. The row gives no clock authority, target endpoint, returned value or subsequent use.

<a id="relationship--30ee835f-64a1-4e14-8c9c-648e24fc9b0b"></a>
#### Operation Wocao · C0014

`relationship--30ee835f-64a1-4e14-8c9c-648e24fc9b0b` @ 2026-07-31T18:47:31.462Z · catalog only.

Subject revision · `campaign--b03d5112-e23a-4ac8-add0-be7502d24eff` @ 2026-07-31T18:47:30.910Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **System utility** (catalog). Operation Wocao explicitly links the named command to retrieving the current time of a compromised system.

**FoxIT Wocao December 2019** · unavailable. Dantzig, M. v., Schamper, E. (2019, December 19). Operation Wocao: Shining a light on one of China’s hidden hacking groups. Retrieved October 8, 2020.

Citation `relationship--30ee835f-64a1-4e14-8c9c-648e24fc9b0b@2026-07-31T18:47:31.462Z/external_references/0` · 1 description marker(s).

Identity · curl 28: curl: (28) Operation timed out after 18003 milliseconds with 0 bytes received. Observed title · —.

0 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://www.fox-it.com/media/kadlze5c/201912_report_operation_wocao.pdf>) · [Returned location](<https://www.fox-it.com/media/kadlze5c/201912_report_operation_wocao.pdf>) · HTTP unavailable · 2026-12-10T18:24:57.847402+00:00.

<a id="relationship--fd5f7b22-1af7-40f7-a43f-47fd6352c634"></a>
#### PAKLOG · S1233

`relationship--fd5f7b22-1af7-40f7-a43f-47fd6352c634` @ 2026-04-29T14:23:06.269Z · report passage.

Subject revision · `malware--0bf64997-7ce1-43e5-b01a-bcd2bf5dc87f` @ 2025-10-21T16:53:47.769Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **Event-time sample** (catalog). PAKLOG obtains the timestamp associated with a keypress event.
- [T1124-artifact](#T1124-artifact) · **Event-stamped record** (catalog and report). The time is logged against that event. A durable association with an event is additional evidence beyond a current clock value.

**Zscaler PAKLOG CorkLog SplatCloak Splatdropper April 2025** · passage supported. Sudeep Singh. (2025, April 16). Latest Mustang Panda Arsenal: PAKLOG, CorKLOG, and SplatCloak \| P2. Retrieved September 12, 2025.

Citation `relationship--fd5f7b22-1af7-40f7-a43f-47fd6352c634@2026-04-29T14:23:06.269Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · Mustang Panda: PAKLOG, CorKLOG, and SplatCloak \| ThreatLabz.

150 parsed blocks · 1 topical · 1 selected for contextual review.
[Cited source](<https://www.zscaler.com/blogs/security-research/latest-mustang-panda-arsenal-paklog-corklog-and-splatcloak-p2>) · [Returned location](<https://www.zscaler.com/blogs/security-research/latest-mustang-panda-arsenal-paklog-corklog-and-splatcloak-p2>) · HTTP 200 · 2026-12-10T18:24:58.165870+00:00.
Edition SHA-256 · `882f8b370df11ae767a9621254df4ee084020a8bf997e6c94f63955f89148cd0`.

**Source reports** · The PAKLOG analysis describes a timestamp in the record for an individual keypress.
MC warrant · supported · [T1124-artifact](#T1124-artifact) · elements m, Q. The field is tied to the logged event. The source does not calibrate the clock or demonstrate its claimed precision.
Passage · /html[1]/body[1]/div[1]/div[1]/div[1]/main[1]/div[1]/div[11]/div[1]/div[1]/div[1]/div[1]/div[1]/div[1]/ul[1]/li[2] · normalized characters [0, 337) · `1cdd10da7fccac2f77304f51` · parser atlas-html-blocks/1 · block SHA-256 `76b9dceeef4fd48f5843817b99861b246e1855a155112c6521a3130bc11df769`.

<a id="relationship--96f5f2ec-28e6-4ed4-853e-9c6cadbe3dda"></a>
#### PipeMon · S0501

`relationship--96f5f2ec-28e6-4ed4-853e-9c6cadbe3dda` @ 2026-04-29T14:23:06.131Z · report passage.

Subject revision · `malware--8393dac0-0583-456a-9372-fd81691bca20` @ 2024-04-11T00:26:37.214Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-transfer](#T1124-transfer) · **Zone carried in report** (catalog and report). PipeMon can send the compromised host's time-zone information. The explicit result is a zone-bearing transmission.

Alternatives · Direct inspection of local zone configuration would need evidence of acquisition distinct from the send.

**ESET PipeMon May 2020** · passage supported. Tartare, M. et al. (2020, May 21). No “Game over” for the Winnti Group. Retrieved August 24, 2020.

Citation `relationship--96f5f2ec-28e6-4ed4-853e-9c6cadbe3dda@2026-04-29T14:23:06.131Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · No “Game over” for the Winnti Group.

181 parsed blocks · 4 topical · 4 selected for contextual review.
[Cited source](<https://www.welivesecurity.com/2020/05/21/no-game-over-winnti-group/>) · [Returned location](<https://www.eset.com/blog/en/research/no-game-over-winnti-group/>) · HTTP 200 · 2026-12-10T18:24:58.402492+00:00.
Edition SHA-256 · `fef68b97911ab8733f7d02d32f29d064d4895dc09b9e2fcb5992911f520d995d`.

**Source reports** · The original PipeMon variant has a reported operation that sends time-zone information with other host attributes.
MC warrant · supported · [T1124-transfer](#T1124-transfer) · elements m, Q. The operation describes a capability. It does not establish delivery or identify the method used to obtain the zone.
Passage · /html[1]/body[1]/div[1]/div[1]/div[1]/div[1]/div[1]/div[2]/p[57] · normalized characters [100, 715) · `dfaea1e078eda15d89b17bb6` · parser atlas-html-blocks/1 · block SHA-256 `20d83c2549161c496a90c7bd50f2d7a3ddedb46e5085206187c1b10eb7efdbfd`.

<a id="relationship--44de6f93-f752-41cd-9372-0e0280c51ee9"></a>
#### PlugX · S0013

`relationship--44de6f93-f752-41cd-9372-0e0280c51ee9` @ 2026-04-29T14:23:06.019Z · report passage.

Subject revision · `malware--64fa0de0-6240-41f4-8638-f4ca7ed528fd` @ 2026-05-12T15:12:00.734Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **Software-provided field** (catalog and report). PlugX is attributed system time through its own information command. This supports a returned field with no specified underlying clock API.
- [T1124-elapsed](#T1124-elapsed) · **ESET lists calendar fields and a tick counter in the information structure returned by Korplug, a catalog alias for PlugX.** (report). ESET lists calendar fields and a tick counter in the information structure returned by Korplug, a catalog alias for PlugX.

**Eset PlugX Korplug Mustang Panda March 2022** · passage supported. Alexandre Cote Cyr. (2022, March 23). Mustang Panda’s Hodur: Old tricks, new Korplug variant. Retrieved September 9, 2025.

Citation `relationship--44de6f93-f752-41cd-9372-0e0280c51ee9@2026-04-29T14:23:06.019Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · Mustang Panda’s Hodur: Old tricks, new Korplug variant.

139 parsed blocks · 4 topical · 4 selected for contextual review.
[Cited source](<https://www.welivesecurity.com/2022/03/23/mustang-panda-hodur-old-tricks-new-korplug-variant/>) · [Returned location](<https://www.eset.com/blog/en/research/mustang-panda-hodur-old-tricks-new-korplug-variant/>) · HTTP 200 · 2026-12-10T18:24:58.511511+00:00.
Edition SHA-256 · `45073dd14e5c75c2a954af318cd298f6ed40e842efb90e978c9b32be94805a3f`.

**Source reports** · ESET lists calendar fields and a tick counter in the information structure returned by Korplug, a catalog alias for PlugX.
MC warrant · partial · [T1124-clock](#T1124-clock), [T1124-elapsed](#T1124-elapsed) · elements Q. The fields characterize this analyzed variant. No actual reading, clock correction or wait duration is shown.
Passage · /html[1]/body[1]/div[1]/div[1]/div[1]/div[1]/div[1]/div[2]/p[63] · normalized characters [25, 655) · `f567d05cebda2b4ac65e0cf9` · parser atlas-html-blocks/1 · block SHA-256 `d87e5cb1ffb389253b364e669a3b490593cd23a88fd4f7c9d4a10ef8441324c3`.

<a id="relationship--6b38f460-e309-4ab1-bbc9-bd0bb30f4af9"></a>
#### PowerDuke · S0139

`relationship--6b38f460-e309-4ab1-bbc9-bd0bb30f4af9` @ 2026-04-29T14:23:06.071Z · report passage.

Subject revision · `malware--00c3bfcb-99bd-4767-8c03-b08f585f5c8a` @ 2025-04-25T14:42:30.325Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-history](#T1124-history) · **Build-time field** (catalog). PowerDuke can retrieve machine build time, a past event associated with the system.
- [T1124-clock](#T1124-clock) · **Current time value** (catalog and report). The entry separately lists a command for the time itself.
- [T1124-zone](#T1124-zone) · **Configuration read** (catalog and report). Time zone is the third, explicitly different, temporal object.
- [T1124-elapsed](#T1124-elapsed) · **A separate PowerDuke table entry defines its uptime result as seconds since boot.** (report). A separate PowerDuke table entry defines its uptime result as seconds since boot.

**Volexity PowerDuke November 2016** · passage supported. Adair, S.. (2016, November 9). PowerDuke: Widespread Post-Election Spear Phishing Campaigns Targeting Think Tanks and NGOs. Retrieved January 11, 2017.

Citation `relationship--6b38f460-e309-4ab1-bbc9-bd0bb30f4af9@2026-04-29T14:23:06.071Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · PowerDuke: Widespread Post-Election Spear Phishing Campaigns Targeting Think Tanks and NGOs \| Volexity.

122 parsed blocks · 2 topical · 2 selected for contextual review.
[Cited source](<https://www.volexity.com/blog/2016/11/09/powerduke-post-election-spear-phishing-campaigns-targeting-think-tanks-and-ngos/>) · [Returned location](<https://www.volexity.com/blog/2016/11/09/powerduke-post-election-spear-phishing-campaigns-targeting-think-tanks-and-ngos/>) · HTTP 200 · 2026-12-10T18:24:58.652159+00:00.
Edition SHA-256 · `fdff627605281c629ee78293e05f45c15fce3668f3257c58e1638a4622d4a421`.

**Source reports** · The PowerDuke backdoor's time operation returns local time and associated time-zone information.
MC warrant · supported · [T1124-clock](#T1124-clock), [T1124-zone](#T1124-zone) · elements m, Q. These fields are distinct. This table entry does not establish a historical system build time.
Passage · /html[1]/body[1]/main[1]/div[1]/section[1]/div[1]/div[1]/div[1]/table[1]/tbody[1]/tr[14] · normalized characters [0, 68) · `41c1d3dfdb8dfa9af6b1f962` · parser atlas-html-blocks/1 · block SHA-256 `f952baaae9f77c4bf71bef7248976d9388448afde1f3cfe83a86974d56d5edbc`.

**Source reports** · A separate PowerDuke table entry defines its uptime result as seconds since boot.
MC warrant · supported · [T1124-elapsed](#T1124-elapsed) · elements Q. Elapsed seconds are not the timestamp of the boot event.
Passage · /html[1]/body[1]/main[1]/div[1]/section[1]/div[1]/div[1]/div[1]/table[1]/tbody[1]/tr[15] · normalized characters [0, 46) · `89722b9b7b3e8a7832cb1b76` · parser atlas-html-blocks/1 · block SHA-256 `0ca9e239d40df57bc22563a387a11fdf5bf6f429222ebb40e9897ee10c517196`.

<a id="relationship--d8427910-3c8f-4633-966f-e1a2a8d7c31c"></a>
#### Proxysvc · S0238

`relationship--d8427910-3c8f-4633-966f-e1a2a8d7c31c` @ 2026-04-29T14:23:06.220Z · catalog only.

Subject revision · `malware--069af411-9b24-4e85-b26c-623d035bbe84` @ 2025-10-22T03:00:39.798Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **Current time value** (catalog). Proxysvc collects the system time during reconnaissance, with return to a server identified as the purpose.

Alternatives · Delivery of an individual time field remains open unless the return or transmission is independently supported.

**McAfee GhostSecret** · unavailable. Sherstobitoff, R., Malhotra, A. (2018, April 24). Analyzing Operation GhostSecret: Attack Seeks to Steal Data Worldwide. Retrieved May 16, 2018.

Citation `relationship--d8427910-3c8f-4633-966f-e1a2a8d7c31c@2026-04-29T14:23:06.220Z/external_references/0` · 1 description marker(s).

Identity · redirect outside bibliography/publisher HTTPS scope. Observed title · —.

0 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://securingtomorrow.mcafee.com/mcafee-labs/analyzing-operation-ghostsecret-attack-seeks-to-steal-data-worldwide/>) · [Returned location](<https://securingtomorrow.mcafee.com/mcafee-labs/analyzing-operation-ghostsecret-attack-seeks-to-steal-data-worldwide/>) · HTTP 301 · 2026-12-10T18:24:56.629900+00:00.

<a id="relationship--d579558d-586a-4d4c-a10e-9860d61c7232"></a>
#### PUBLOAD · S1228

`relationship--d579558d-586a-4d4c-a10e-9860d61c7232` @ 2026-04-29T14:23:06.217Z · report passage.

Subject revision · `malware--3824852d-1957-4712-9da0-38143723c060` @ 2026-05-12T15:12:00.733Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-elapsed](#T1124-elapsed) · **Tick counter** (catalog and report). PUBLOAD collects a machine tick count. The field measures relative progress rather than a date.

**2025_IBM_PUBLOAD_TONESHELL_HIUPAN_CLAIMLOADER_MUSTANG PANDA** · passage supported. Golo Muhr, Joshua Chung. (2025, May 15). Hive0154 targeting US, Philippines, Pakistan and Taiwan in suspected espionage campaign. Retrieved August 4, 2025.

Citation `relationship--d579558d-586a-4d4c-a10e-9860d61c7232@2026-04-29T14:23:06.217Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · Hive0154 targeting US, Philippines, Pakistan and Taiwan in suspected espionage campaign \| IBM.

266 parsed blocks · 1 topical · 1 selected for contextual review.
[Cited source](<https://www.ibm.com/think/x-force/hive0154-targeting-us-philippines-pakistan-taiwan>) · [Returned location](<https://www.ibm.com/think/x-force/hive0154-targeting-us-philippines-pakistan-taiwan>) · HTTP 200 · 2026-12-10T18:24:58.900485+00:00.
Edition SHA-256 · `f6825d36f0e1222a35247082fa723f84839b68e42e005879ce0e8a611ba92137`.

**Source reports** · The PUBLOAD section identifies the machine's tick counter among the fields its main loop enumerates.
MC warrant · supported · [T1124-elapsed](#T1124-elapsed) · elements m, Q. The witness and preceding list introduction support a counter read. They do not supply a particular returned count.
Passage · /html[1]/body[1]/c4d-video-cta-container[1]/div[3]/div[1]/div[4]/c4d-table-of-contents[1]/div[1]/div[1]/div[1]/div[54]/div[1]/ul[1]/li[2] · normalized characters [0, 41) · `d0a0546e8be2f7d5d6ffe9c5` · parser atlas-html-blocks/1 · block SHA-256 `7e582e8b1f61ed226a9d81d9732bd33e1921c51720fba1cdde4fdaa8bc197c89`.

<a id="relationship--401790f5-abf5-4523-ac98-b200d3b34a7e"></a>
#### QakBot · S0650

`relationship--401790f5-abf5-4523-ac98-b200d3b34a7e` @ 2026-04-29T14:23:06.012Z · report passage.

Subject revision · `malware--edc5e045-5401-42bb-ad92-52b5b2ee0de9` @ 2024-11-17T13:02:32.758Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **Interface unspecified** (catalog and report). QakBot can identify a targeted host's system time. The description ends at that retrieval capability.
- [T1124-elapsed](#T1124-elapsed) · **The QakBot analysis describes an outbound information report carrying system time, device uptime and the program's own uptime.** (report). The QakBot analysis describes an outbound information report carrying system time, device uptime and the program's own uptime.
- [T1124-transfer](#T1124-transfer) · **The QakBot analysis describes an outbound information report carrying system time, device uptime and the program's own uptime.** (report). The QakBot analysis describes an outbound information report carrying system time, device uptime and the program's own uptime.

**Kaspersky QakBot September 2021** · passage supported. Kuzmenko, A. et al. (2021, September 2). QakBot technical analysis. Retrieved September 27, 2021.

Citation `relationship--401790f5-abf5-4523-ac98-b200d3b34a7e@2026-04-29T14:23:06.012Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · Technical analysis of the QakBot banking Trojan \| Securelist.

232 parsed blocks · 2 topical · 2 selected for contextual review.
[Cited source](<https://securelist.com/qakbot-technical-analysis/103931/>) · [Returned location](<https://securelist.com/qakbot-technical-analysis/103931/>) · HTTP 200 · 2026-12-10T18:24:59.053062+00:00.
Edition SHA-256 · `ef78b6590ad3437444a6bc0984850f03fec77aa7a960690641764d27e46fcad4`.

**Source reports** · The QakBot analysis describes an outbound information report carrying system time, device uptime and the program's own uptime.
MC warrant · supported · [T1124-clock](#T1124-clock), [T1124-elapsed](#T1124-elapsed), [T1124-transfer](#T1124-transfer) · elements Q. The two duration fields concern different entities. No actual values or delivery receipt are shown.
Passage · /html[1]/body[1]/main[1]/section[2]/div[1]/article[1]/div[1]/div[1]/div[2]/div[1]/div[1]/div[2]/div[1]/ul[5]/li[1] · normalized characters [21, 651) · `49a410f64cc21a48a35a2f38` · parser atlas-html-blocks/1 · block SHA-256 `81f7e33850d95d008f3c7372ac994ea3500aa00b0a350322f9eeea296381eff7`.

<a id="relationship--5779f61c-d06b-424d-92b9-3690e5d42a42"></a>
#### Raccoon Stealer · S1148

`relationship--5779f61c-d06b-424d-92b9-3690e5d42a42` @ 2026-04-29T14:23:06.045Z · catalog only.

Subject revision · `malware--b5a8fb8b-4ff1-43e5-a1ad-75ae565f5175` @ 2025-10-14T21:40:02.258Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-zone](#T1124-zone) · **Configuration read** (catalog). Raccoon Stealer gathers a machine's zone data. No offset, region mapping or host location is specified.

**Sekoia Raccoon2 2022** · unavailable. Pierre Le Bourhis, Quentin Bourgue, &amp; Sekoia TDR. (2022, June 29). Raccoon Stealer v2 - Part 2: In-depth analysis. Retrieved August 1, 2024.

Citation `relationship--5779f61c-d06b-424d-92b9-3690e5d42a42@2026-04-29T14:23:06.045Z/external_references/0` · 1 description marker(s).

Identity · redirect outside bibliography/publisher HTTPS scope. Observed title · —.

0 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://blog.sekoia.io/raccoon-stealer-v2-part-2-in-depth-analysis/>) · [Returned location](<https://blog.sekoia.io/raccoon-stealer-v2-part-2-in-depth-analysis/>) · HTTP 301 · 2026-12-10T18:24:59.246323+00:00.

**S2W Racoon 2022** · unavailable. S2W TALON. (2022, June 16). Raccoon Stealer is Back with a New Version. Retrieved August 1, 2024.

Citation `relationship--5779f61c-d06b-424d-92b9-3690e5d42a42@2026-04-29T14:23:06.045Z/external_references/1` · 1 description marker(s).

Identity · HTTP 403. Observed title · —.

0 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://medium.com/s2wblog/raccoon-stealer-is-back-with-a-new-version-5f436e04b20d>) · [Returned location](<https://medium.com/s2wblog/raccoon-stealer-is-back-with-a-new-version-5f436e04b20d>) · HTTP 403 · 2026-12-10T18:24:59.422521+00:00.

<a id="relationship--4c3890f0-378d-4cef-8db7-0258161ff3f7"></a>
#### RTM · S0148

`relationship--4c3890f0-378d-4cef-8db7-0258161ff3f7` @ 2026-04-29T14:23:06.029Z · report passage.

Subject revision · `malware--92ec0cbd-2c30-44a2-b270-73f4ec949841` @ 2025-04-16T20:38:23.633Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-zone](#T1124-zone) · **Configuration read** (catalog). RTM can obtain the victim's time zone. The row does not specify how the value is represented.
- [T1124-transfer](#T1124-transfer) · **The RTM technical report lists the host time zone in an information report sent after installation or relaunch.** (report). The RTM technical report lists the host time zone in an information report sent after installation or relaunch.

**ESET RTM Feb 2017** · passage supported. Faou, M. and Boutin, J. (2017, February). Read The Manual: A Guide to the RTM Banking Trojan. Retrieved March 9, 2017.

Citation `relationship--4c3890f0-378d-4cef-8db7-0258161ff3f7@2026-04-29T14:23:06.029Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · Read The Manual A Guide to the RTM Banking Trojan Matthieu Faou &amp; Jean-Ian Boutin February 2017.

239 parsed blocks · 1 topical · 1 selected for contextual review.
[Cited source](<https://www.welivesecurity.com/wp-content/uploads/2017/02/Read-The-Manual.pdf>) · [Returned location](<https://web-assets.esetstatic.com/wls/2017/02/Read-The-Manual.pdf>) · HTTP 200 · 2026-12-10T18:24:59.513203+00:00.
Edition SHA-256 · `3fd3699ee1892cf8ec2c48506a863900b190bf3ef42d72bdfd05af47aa359ef9`.

**Source reports** · The RTM technical report lists the host time zone in an information report sent after installation or relaunch.
MC warrant · supported · [T1124-transfer](#T1124-transfer) · elements m, Q. This directly supports the outbound field. The local acquisition interface is unreported.
Passage · page 17, paragraph 6 · normalized characters [0, 436) · `39095f4236b7a16b30115a87` · parser atlas-pdf-native/1 · block SHA-256 `faf5222076a9be4208a1a0dd98e7f48e1c79950e0be0afc53ea235c7d25d4f32`.

<a id="relationship--088c3553-db7f-4e97-9f32-75e483d59cba"></a>
#### ShadowPad · S0596

`relationship--088c3553-db7f-4e97-9f32-75e483d59cba` @ 2026-04-29T14:23:05.915Z · report passage.

Subject revision · `malware--ec9e00dd-0313-4d5b-8105-c20aa47abffc` @ 2025-10-22T03:18:16.948Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **Date and time value** (catalog and report). ShadowPad has collected the current system date and time. The catalog attributes collection rather than just a possible use.
- [T1124-derived](#T1124-derived) · **The ShadowPad analysis describes using the current calendar month and year to generate a name.** (report). The ShadowPad analysis describes using the current calendar month and year to generate a name.

**Kaspersky ShadowPad Aug 2017** · passage supported. Kaspersky Lab. (2017, August). ShadowPad: popular server management software hit in supply chain attack. Retrieved March 22, 2021.

Citation `relationship--088c3553-db7f-4e97-9f32-75e483d59cba@2026-04-29T14:23:05.915Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · ShadowPad: popular server management software hit in supply chain attack Part 2: Technical Details.

100 parsed blocks · 11 topical · 4 selected for contextual review.
[Cited source](<https://media.kasperskycontenthub.com/wp-content/uploads/sites/43/2017/08/07172148/ShadowPad_technical_description_PDF.pdf>) · [Returned location](<https://media.kasperskycontenthub.com/wp-content/uploads/sites/43/2017/08/07172148/ShadowPad_technical_description_PDF.pdf>) · HTTP 200 · 2026-12-10T18:24:59.526489+00:00.
Edition SHA-256 · `09cfb700c34918c817982fe26b1a1078d5c52247a36537e7d7c61e778adda169`.

**Source reports** · The ShadowPad analysis describes using the current calendar month and year to generate a name.
MC warrant · supported · [T1124-clock](#T1124-clock), [T1124-derived](#T1124-derived) · elements m. This supports the use of calendar components. It does not establish that the component queried a full date and time. The sample build dates elsewhere in the report concern different events.
Passage · page 3, paragraph 5 · normalized characters [54, 620) · `710ea39e052e302c3043e051` · parser atlas-pdf-native/1 · block SHA-256 `afd9a6af71414677b7ac565b8eee9afdea157c1233357e0344f3982e7e89c2ad`.

<a id="relationship--0024d82d-97ea-4dc5-81a1-8738862e1f3b"></a>
#### Shamoon · S0140

`relationship--0024d82d-97ea-4dc5-81a1-8738862e1f3b` @ 2026-04-29T14:23:05.903Z · report passage.

Subject revision · `malware--8901ac23-6b50-410c-b0dd-d8174a86f9b3` @ 2024-11-17T16:07:44.262Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **Current time value** (catalog). Shamoon obtains system time as an input.
- [T1124-decision](#T1124-decision) · **Threshold comparison** (catalog and report). Activation depends on comparing the reading with a preset date. This yields a condition verdict distinct from retrieval.
- [T1124-remote](#T1124-remote) · **The same report describes obtaining the time of day from a remote system for a scheduling calculation.** (report). The same report describes obtaining the time of day from a remote system for a scheduling calculation.

**Palo Alto Shamoon Nov 2016** · passage supported. Falcone, R.. (2016, November 30). Shamoon 2: Return of the Disttrack Wiper. Retrieved January 11, 2017.

Citation `relationship--0024d82d-97ea-4dc5-81a1-8738862e1f3b@2026-04-29T14:23:05.903Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · Shamoon 2: Return of the Disttrack Wiper.

149 parsed blocks · 4 topical · 4 selected for contextual review.
[Cited source](<http://researchcenter.paloaltonetworks.com/2016/11/unit42-shamoon-2-return-disttrack-wiper/>) · [Returned location](<https://unit42.paloaltonetworks.com/unit42-shamoon-2-return-disttrack-wiper/>) · HTTP 200 · 2026-12-10T18:24:59.621852+00:00.
Edition SHA-256 · `9008d7e99ad6db08b8a701d8ef059eb8db0e6ba1b2ef9e298f83441b102e27b2`.

**Source reports** · The Shamoon 2 report describes a decision that compares the host clock with a preset date.
MC warrant · supported · [T1124-decision](#T1124-decision) · elements P, m. The comparison and its operands are explicit. Subsequent actions are outside the scope of this warrant.
Passage · /html[1]/body[1]/main[1]/section[2]/div[1]/div[1]/div[1]/div[1]/div[1]/p[20] · normalized characters [0, 561) · `2094373b62336218cf834c1a` · parser atlas-html-blocks/1 · block SHA-256 `79ea97ba76a0ee2657fe46dbe260052d5bd3910c67501e0ad81d4f5d1a647698`.

**Source reports** · The same report describes obtaining the time of day from a remote system for a scheduling calculation.
MC warrant · supported · [T1124-remote](#T1124-remote) · elements m, Q. This supports an external time reference in that sample. It supplies no clock synchronization or accuracy result.
Passage · /html[1]/body[1]/main[1]/section[2]/div[1]/div[1]/div[1]/div[1]/div[1]/p[13] · normalized characters [231, 744) · `d1bde6c9f6c0e5087e2a5918` · parser atlas-html-blocks/1 · block SHA-256 `5b6d3da14ea592f3d4ece756635ff2cf84a50bd1c17ed2ce26fd0133048fc1d8`.

**Unit 42 Shamoon3 2018** · passage supported. Falcone, R. (2018, December 13). Shamoon 3 Targets Oil and Gas Organization. Retrieved March 14, 2019.

Citation `relationship--0024d82d-97ea-4dc5-81a1-8738862e1f3b@2026-04-29T14:23:05.903Z/external_references/1` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · Shamoon 3 Targets Oil and Gas Organization.

179 parsed blocks · 3 topical · 3 selected for contextual review.
[Cited source](<https://unit42.paloaltonetworks.com/shamoon-3-targets-oil-gas-organization/>) · [Returned location](<https://unit42.paloaltonetworks.com/shamoon-3-targets-oil-gas-organization/>) · HTTP 200 · 2026-12-10T18:24:59.659345+00:00.
Edition SHA-256 · `bdf7526a5e5fa5afef3e77dfdf50310e8aabb512ddba754ed4027ba57f59a393`.

**Source reports** · The Shamoon 3 analysis describes using a stored date as a criterion against the system date.
MC warrant · supported · [T1124-decision](#T1124-decision) · elements P, m. This reports a sample-specific temporal predicate. There is no measured result from a particular endpoint.
Passage · /html[1]/body[1]/main[1]/section[2]/div[1]/div[1]/div[1]/div[1]/div[1]/p[7] · normalized characters [0, 485) · `09a71b25d52b6b729c9dd2c3` · parser atlas-html-blocks/1 · block SHA-256 `914b82df79d3ef5c99e0f6c0430c091f8d0ccbcfa1876206fe2d55f597616111`.

<a id="relationship--e0b5c501-c949-4b60-8e2e-37a584dba8fe"></a>
#### SHARPSTATS · S0450

`relationship--e0b5c501-c949-4b60-8e2e-37a584dba8fe` @ 2026-04-29T14:23:06.231Z · catalog only.

Subject revision · `malware--73c4711b-407a-449d-b269-e3b1531fe7a9` @ 2025-04-16T20:38:17.168Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **Date and time value** (catalog). SHARPSTATS can identify a compromised host's current date and time. There is no attributed state change on the host clock.

**TrendMicro POWERSTATS V3 June 2019** · identity open. Lunghi, D. and Horejsi, J.. (2019, June 10). MuddyWater Resurfaces, Uses Multi-Stage Backdoor POWERSTATS V3 and New Post-Exploitation Tools. Retrieved May 14, 2020.

Citation `relationship--e0b5c501-c949-4b60-8e2e-37a584dba8fe@2026-04-29T14:23:06.231Z/external_references/0` · 1 description marker(s).

Identity · observed title differs from bibliography. Observed title · Research, News, and Perspectives \| Trend Micro (US).

143 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://blog.trendmicro.com/trendlabs-security-intelligence/muddywater-resurfaces-uses-multi-stage-backdoor-powerstats-v3-and-new-post-exploitation-tools/>) · [Returned location](<https://www.trendmicro.com/en_us/research.html>) · HTTP 200 · 2026-12-10T18:24:59.674505+00:00.
Edition SHA-256 · `c6eef7d4f29a33397236e0ce2a0e204546d9fc1afb6e91a9520cfd9eb30f3b69`.

<a id="relationship--01091a22-80ad-490b-bcc6-5bb5c8b1c9c5"></a>
#### ShrinkLocker · S1178

`relationship--01091a22-80ad-490b-bcc6-5bb5c8b1c9c5` @ 2026-04-29T14:23:05.904Z · report passage.

Subject revision · `malware--3fc44c12-b16e-4de1-8869-cf0eb4446070` @ 2026-05-12T15:12:00.733Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **Host timestamp** (catalog). ShrinkLocker retrieves a system timestamp.
- [T1124-derived](#T1124-derived) · **Time input to generated value** (catalog and report). The timestamp contributes to generating another value. This supports dependence on a temporal input without specifying the other inputs or generated value.

**Splunk ShrinkLocker 2024** · passage supported. Splunk Threat Research Team , Teoderick Contreras. (2024, September 5). ShrinkLocker Malware: Abusing BitLocker to Lock Your Data. Retrieved December 7, 2024.

Citation `relationship--01091a22-80ad-490b-bcc6-5bb5c8b1c9c5@2026-04-29T14:23:05.904Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · ShrinkLocker Malware: Abusing BitLocker to Lock Your Data \| Splunk.

126 parsed blocks · 1 topical · 1 selected for contextual review.
[Cited source](<https://www.splunk.com/en_us/blog/security/shrinklocker-malware-abusing-bitlocker-to-lock-your-data.html>) · [Returned location](<https://www.splunk.com/en_us/blog/security/shrinklocker-malware-abusing-bitlocker-to-lock-your-data.html>) · HTTP 200 · 2026-12-10T18:24:59.732258+00:00.
Edition SHA-256 · `987c79f1456685d11068ec12bd654863a4f12d20c1b6d72bfd7421e947e00a39`.

**Source reports** · The ShrinkLocker analysis says a generated value uses the current timestamp alongside other host data.
MC warrant · supported · [T1124-derived](#T1124-derived) · elements m, Q. The value has several inputs. The passage gives no basis for inferring uniqueness or reconstructing the time from the result.
Passage · /html[1]/body[1]/main[1]/div[1]/p[39] · normalized characters [0, 308) · `fb8d76007b58f7c937db18c9` · parser atlas-html-blocks/1 · block SHA-256 `482645ef99135efbf785527f5c87d396a1f59fa38431a251a11cdc106bc19375`.

<a id="relationship--10cf6efc-6415-4a80-834a-565057e76474"></a>
#### Sidewinder · G0121

`relationship--10cf6efc-6415-4a80-834a-565057e76474` @ 2026-07-31T18:47:51.712Z · catalog only.

Subject revision · `intrusion-set--3fc023b2-c5cc-481d-9c3e-70141ae1a87e` @ 2026-07-31T18:47:50.955Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **Software-mediated read** (catalog). Sidewinder used tools to obtain the current system time. Specific interface and data representation are unreported.

**ATT Sidewinder January 2021** · unavailable. Hegel, T. (2021, January 13). A Global Perspective of the SideWinder APT. Retrieved January 27, 2021.

Citation `relationship--10cf6efc-6415-4a80-834a-565057e76474@2026-07-31T18:47:51.712Z/external_references/0` · 1 description marker(s).

Identity · curl 60: curl: (60) SSL certificate problem: certificate has expired More details here: https://curl.se/docs/sslcerts.html  curl failed to verify the legitimacy of the server and therefore could not establish . Observed title · —.

0 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://cdn-cybersecurity.att.com/docs/global-perspective-of-the-sidewinder-apt.pdf>) · [Returned location](<https://cdn-cybersecurity.att.com/docs/global-perspective-of-the-sidewinder-apt.pdf>) · HTTP unavailable · 2026-12-10T18:25:00.150732+00:00.

<a id="relationship--fe1e198f-8345-4301-a4a2-17c56de0fc52"></a>
#### SIGHTGRAB · S9058

`relationship--fe1e198f-8345-4301-a4a2-17c56de0fc52` @ 2026-09-28T16:47:22.879Z · catalog only.

Subject revision · `malware--53450019-1b2f-4912-bb3a-004bb1d7f177` @ 2026-10-01T22:15:12.580Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **Host timestamp** (catalog). SIGHTGRAB gathers time from the victim host.
- [T1124-artifact](#T1124-artifact) · **Time-bearing directory name** (catalog). The time contributes to the naming of created folders. The resulting directory name is a distinct observable object.

**Mandiant_UNC1549_Nov2025** · unavailable. El-Banna, M., et al. (2025, November 17). Frontline Intelligence: Analysis of UNC1549 TTPs, Custom Tools, and Malware Targeting the Aerospace and Defense Ecosystem. Retrieved September 28, 2026.

Citation `relationship--fe1e198f-8345-4301-a4a2-17c56de0fc52@2026-09-28T16:47:22.879Z/external_references/0` · 1 description marker(s).

Identity · curl 56: curl: (56) Failure writing output to destination, passed 1186 returned 0. Observed title · —.

0 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://cloud.google.com/blog/topics/threat-intelligence/analysis-of-unc1549-ttps-targeting-aerospace-defense>) · [Returned location](<https://cloud.google.com/blog/topics/threat-intelligence/analysis-of-unc1549-ttps-targeting-aerospace-defense>) · HTTP unavailable · 2026-12-10T18:25:00.198029+00:00.

<a id="relationship--6316bedb-6962-4da1-8714-08b414fa7c73"></a>
#### SILENTTRINITY · S0692

`relationship--6316bedb-6962-4da1-8714-08b414fa7c73` @ 2026-04-29T14:23:06.060Z · catalog only.

Subject revision · `tool--1244e058-fa10-48cb-b484-0bcf671107ae` @ 2025-04-30T13:26:45.728Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-history](#T1124-history) · **Start-time field** (catalog). SILENTTRINITY collects a start-time field from the host. A historical starting instant differs from a duration.

Catalog qualification · The catalog does not identify what started. Boot time and another start event remain alternatives.

**GitHub SILENTTRINITY Modules July 2019** · unavailable. Salvati, M. (2019, August 6). SILENTTRINITY Modules. Retrieved March 24, 2022.

Citation `relationship--6316bedb-6962-4da1-8714-08b414fa7c73@2026-04-29T14:23:06.060Z/external_references/0` · 1 description marker(s).

Identity · curl 56: curl: (56) Failure writing output to destination, passed 16375 returned 0. Observed title · —.

0 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://github.com/byt3bl33d3r/SILENTTRINITY/tree/master/silenttrinity/core/teamserver/modules/boo>) · [Returned location](<https://github.com/byt3bl33d3r/SILENTTRINITY/tree/master/silenttrinity/core/teamserver/modules/boo>) · HTTP unavailable · 2026-12-10T18:25:00.204834+00:00.

<a id="relationship--14e836d1-af9e-423e-8a8d-ad2ab169667f"></a>
#### SombRAT · S0615

`relationship--14e836d1-af9e-423e-8a8d-ad2ab169667f` @ 2026-04-29T14:23:05.933Z · catalog only.

Subject revision · `malware--425771c5-48b4-4ecd-9f95-74ed3fc9da59` @ 2025-04-16T20:38:04.000Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **System utility** (catalog). SombRAT has a capability to run a time query to discover current host time. The entry does not claim an observed execution.

**BlackBerry CostaRicto November 2020** · identity open. The BlackBerry Research and Intelligence Team. (2020, November 12). The CostaRicto Campaign: Cyber-Espionage Outsourced. Retrieved May 24, 2021.

Citation `relationship--14e836d1-af9e-423e-8a8d-ad2ab169667f@2026-04-29T14:23:05.933Z/external_references/0` · 1 description marker(s).

Identity · observed title differs from bibliography. Observed title · Secure Communications Blog.

11 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://blogs.blackberry.com/en/2020/11/the-costaricto-campaign-cyber-espionage-outsourced>) · [Returned location](<https://www.blackberry.com/en/secure-communications/insights/blog>) · HTTP 200 · 2026-12-10T18:25:00.533171+00:00.
Edition SHA-256 · `5b0362153261dd870d56061a794f1bdd70d5cd3432f166b58981fc5ef13ab34e`.

**CISA AR21-126A FIVEHANDS May 2021** · identity open. CISA. (2021, May 6). Analysis Report (AR21-126A) FiveHands Ransomware. Retrieved June 7, 2021.

Citation `relationship--14e836d1-af9e-423e-8a8d-ad2ab169667f@2026-04-29T14:23:05.933Z/external_references/1` · 1 description marker(s).

Identity · observed title differs from bibliography. Observed title · FiveHands Ransomware \| CISA.

102 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://us-cert.cisa.gov/ncas/analysis-reports/ar21-126a>) · [Returned location](<https://www.cisa.gov/news-events/analysis-reports/ar21-126a>) · HTTP 200 · 2026-12-10T18:25:00.563098+00:00.
Edition SHA-256 · `e08e8eb3f0add020c9759357ff0e9927791894d1e569ba059fcca9aec057fbb4`.

<a id="relationship--6e9690c6-f3d0-476a-969e-9d56e12c8b95"></a>
#### StarProxy · S1227

`relationship--6e9690c6-f3d0-476a-969e-9d56e12c8b95` @ 2026-04-29T14:23:06.076Z · report passage.

Subject revision · `malware--e91d3543-ca5d-474b-8b20-5a753ebc6e49` @ 2025-10-21T22:47:13.304Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **System time interface** (catalog and report). StarProxy retrieves a local time structure via a platform interface.
- [T1124-derived](#T1124-derived) · **Time input to generated value** (catalog). That structure is used to generate a seed value. The new value is a derivative, not the original timestamp.

**Zscaler** · passage supported. Sudeep Singh. (2025, April 16). Latest Mustang Panda Arsenal: ToneShell and StarProxy \| P1. Retrieved July 21, 2025.

Citation `relationship--6e9690c6-f3d0-476a-969e-9d56e12c8b95@2026-04-29T14:23:06.076Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · Mustang Panda: ToneShell and StarProxy \| ThreatLabz.

203 parsed blocks · 7 topical · 4 selected for contextual review.
[Cited source](<https://www.zscaler.com/blogs/security-research/latest-mustang-panda-arsenal-toneshell-and-starproxy-p1>) · [Returned location](<https://www.zscaler.com/blogs/security-research/latest-mustang-panda-arsenal-toneshell-and-starproxy-p1>) · HTTP 200 · 2026-12-10T18:25:00.598447+00:00.
Edition SHA-256 · `b12f9e3aa8088c9fc797d1dc2f5f7ab4447f72554bb2bfd416a43147e596a302`.

**Scope challenge** · The report discusses several families. Seed-generation table entries returned for ToneShell cannot support StarProxy's derivative-value placement. The StarProxy passage does support reading local time.

**Source reports** · The StarProxy section explicitly describes reading local system time into a structured value.
MC warrant · supported · [T1124-clock](#T1124-clock) · elements m, Q. The passage binds the time read to StarProxy. Neighboring material on a different tool cannot establish StarProxy's use of a seed.
Passage · /html[1]/body[1]/div[1]/div[1]/div[1]/main[1]/div[1]/div[11]/div[1]/div[1]/div[1]/div[1]/div[1]/div[1]/ul[3]/li[1] · normalized characters [0, 56) · `1a7b8feb5c880d6ef86b6b26` · parser atlas-html-blocks/1 · block SHA-256 `08c10098a15cce9bab2fc5ec62bcafd0ac83d2d7cca236ab2636a350f47d2ebf`.

<a id="relationship--54399f5a-a8ee-4f77-a363-23dd0033af12"></a>
#### StoneDrill · S0380

`relationship--54399f5a-a8ee-4f77-a363-23dd0033af12` @ 2026-04-29T14:23:06.040Z · report passage.

Subject revision · `malware--8dbadf80-468c-4a62-b817-4e4d8b606887` @ 2024-04-11T00:00:54.356Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **Date and time value** (catalog and report). StoneDrill can obtain current machine date and time. Nothing in this entry describes an external reference.

**Kaspersky StoneDrill 2017** · passage supported. Kaspersky Lab. (2017, March 7). From Shamoon to StoneDrill: Wipers attacking Saudi organizations and beyond. Retrieved March 14, 2019.

Citation `relationship--54399f5a-a8ee-4f77-a363-23dd0033af12@2026-04-29T14:23:06.040Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · FROM SHAMOON TO STONEDRILL Wipers attacking Saudi organizations and beyond Version 1.05 2017-03-07.

246 parsed blocks · 5 topical · 4 selected for contextual review.
[Cited source](<https://media.kasperskycontenthub.com/wp-content/uploads/sites/43/2018/03/07180722/Report_Shamoon_StoneDrill_final.pdf>) · [Returned location](<https://media.kasperskycontenthub.com/wp-content/uploads/sites/43/2018/03/07180722/Report_Shamoon_StoneDrill_final.pdf>) · HTTP 200 · 2026-12-10T18:25:00.602163+00:00.
Edition SHA-256 · `6248f98ce5c3c83d0331c8fc4f87f22da43cc5aff3818b16d7de30680f966a4a`.

**Source reports** · The StoneDrill command table describes returning current system and local time.
MC warrant · supported · [T1124-clock](#T1124-clock) · elements Q. The immediately preceding PDF context identifies the StoneDrill command list. The table documents a response type rather than a recorded run.
Passage · page 23, paragraph 5 · normalized characters [0, 108) · `d77622157fc57b63774af7d8` · parser atlas-pdf-native/1 · block SHA-256 `236bcdee2a4a37cf30c0953582c9d7bb7e28f1d0b1ea10f3ed3e7b595b619aee`.

<a id="relationship--8dc0845d-c807-4e30-ac26-086f086b248f"></a>
#### StrifeWater · S1034

`relationship--8dc0845d-c807-4e30-ac26-086f086b248f` @ 2026-04-29T14:23:06.118Z · catalog only.

Subject revision · `malware--fb78294a-7d7a-4d38-8ad0-92e67fddc9f0` @ 2025-06-06T14:56:56.321Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-zone](#T1124-zone) · **Configuration read** (catalog). StrifeWater's field is the victim machine's time zone. No separate clock access is specified.

**Cybereason StrifeWater Feb 2022** · identity open. Cybereason Nocturnus. (2022, February 1). StrifeWater RAT: Iranian APT Moses Staff Adds New Trojan to Ransomware Operations. Retrieved August 15, 2022.

Citation `relationship--8dc0845d-c807-4e30-ac26-086f086b248f@2026-04-29T14:23:06.118Z/external_references/0` · 1 description marker(s).

Identity · observed title differs from bibliography. Observed title · SpiderLabs Blog.

87 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://www.cybereason.com/blog/research/strifewater-rat-iranian-apt-moses-staff-adds-new-trojan-to-ransomware-operations>) · [Returned location](<https://www.levelblue.com/blogs/spiderlabs-blog>) · HTTP 200 · 2026-12-10T18:25:01.057329+00:00.
Edition SHA-256 · `a43268937c2fd76bfee947086fd65fde233a65674256b297648e2ede2b30f8fa`.

<a id="relationship--ce1c1257-f244-4844-8aa5-16992430f9ef"></a>
#### Stuxnet · S0603

`relationship--ce1c1257-f244-4844-8aa5-16992430f9ef` @ 2026-04-29T14:23:06.207Z · catalog only.

Subject revision · `malware--088f1d6e-0783-47c6-9923-9c79b2af43d4` @ 2026-04-24T02:36:25.135Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **Date and time value** (catalog). Stuxnet collects system time and date at infection. This timing describes the collection context, not a schedule decision.

**Nicolas Falliere, Liam O Murchu, Eric Chien February 2011** · identity open. Nicolas Falliere, Liam O Murchu, Eric Chien 2011, February W32.Stuxnet Dossier (Version 1.4) Retrieved November 17, 2024.

Citation `relationship--ce1c1257-f244-4844-8aa5-16992430f9ef@2026-04-29T14:23:06.207Z/external_references/0` · 1 description marker(s).

Identity · bibliography title could not be parsed. Observed title · Security Response W32.Stuxnet Dossier Version 1.4 (February 2011) Nicolas Falliere, Liam O Murchu, and Eric Chien While the bulk of the analysis is complete, Stuxnet is an incredib.

567 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://docs.broadcom.com/doc/security-response-w32-stuxnet-dossier-11-en>) · [Returned location](<https://docs.broadcom.com/doc/security-response-w32-stuxnet-dossier-11-en>) · HTTP 200 · 2026-12-10T18:25:01.060128+00:00.
Edition SHA-256 · `9149e107cd45d248325642116846f51234f5988845e86226ad97df1c7b63ecd7`.

<a id="relationship--544e4a14-6aae-4950-8fed-d1246a98ed06"></a>
#### SUNBURST · S0559

`relationship--544e4a14-6aae-4950-8fed-d1246a98ed06` @ 2026-04-29T14:23:06.040Z · report passage.

Subject revision · `malware--a8839c95-029f-44cf-8f3d-a3cf2039e927` @ 2023-12-26T19:44:49.643Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-elapsed](#T1124-elapsed) · **Uptime value** (catalog and report). SUNBURST is attributed collection of device uptime. There is no associated calendar timestamp in the entry.

**FireEye SUNBURST Backdoor December 2020** · identity open. FireEye. (2020, December 13). Highly Evasive Attacker Leverages SolarWinds Supply Chain to Compromise Multiple Global Victims With SUNBURST Backdoor. Retrieved January 4, 2021.

Citation `relationship--544e4a14-6aae-4950-8fed-d1246a98ed06@2026-04-29T14:23:06.040Z/external_references/0` · 1 description marker(s).

Identity · observed title differs from bibliography. Observed title · Mandiant Cybersecurity Consulting \| Google Cloud.

847 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://www.fireeye.com/blog/threat-research/2020/12/evasive-attacker-leverages-solarwinds-supply-chain-compromises-with-sunburst-backdoor.html>) · [Returned location](<https://cloud.google.com/security/mandiant>) · HTTP 200 · 2026-12-10T18:25:01.065748+00:00.
Edition SHA-256 · `21c909f300ff63c13a86407a1807a399317a8b917b4ab1df1363e49c3bb93a07`.

**Microsoft Analyzing Solorigate Dec 2020** · passage supported. MSTIC. (2020, December 18). Analyzing Solorigate, the compromised DLL file that started a sophisticated cyberattack, and how Microsoft Defender helps protect customers . Retrieved January 5, 2021.

Citation `relationship--544e4a14-6aae-4950-8fed-d1246a98ed06@2026-04-29T14:23:06.040Z/external_references/1` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · Analyzing Solorigate, the compromised DLL file that started a sophisticated cyberattack, and how Microsoft Defender helps protect customers \| Microsoft Security Blog.

202 parsed blocks · 2 topical · 2 selected for contextual review.
[Cited source](<https://www.microsoft.com/security/blog/2020/12/18/analyzing-solorigate-the-compromised-dll-file-that-started-a-sophisticated-cyberattack-and-how-microsoft-defender-helps-protect/>) · [Returned location](<https://www.microsoft.com/en-us/security/blog/2020/12/18/analyzing-solorigate-the-compromised-dll-file-that-started-a-sophisticated-cyberattack-and-how-microsoft-defender-helps-protect/>) · HTTP 200 · 2026-12-10T18:25:01.241703+00:00.
Edition SHA-256 · `024679249ba9c3c0706670098ed0b77ab7b595c8c78bbc4aaa2a18f802cfcc8b`.

**Source reports** · Microsoft includes device uptime among the data fields collected by the Solorigate backdoor, a catalog alias for SUNBURST.
MC warrant · partial · [T1124-elapsed](#T1124-elapsed) · elements Q. The short list entry relies on its surrounding backdoor section. It gives no source interface or value.
Passage · /html[1]/body[1]/div[1]/main[1]/div[2]/div[2]/div[1]/ul[6]/li[7] · normalized characters [0, 13) · `470d198487fde8814b37f9cd` · parser atlas-html-blocks/1 · block SHA-256 `9055552cb6a84f8c3629ef3d9ce955e57bde4e4a59a18d5896c84ec0e8bef1cb`.

<a id="relationship--9414386b-adbf-4117-ba5b-81a242714d83"></a>
#### SVCReady · S1064

`relationship--9414386b-adbf-4117-ba5b-81a242714d83` @ 2026-04-29T14:23:06.127Z · report passage.

Subject revision · `malware--7230ded7-3b1a-4d6e-9735-d0ffd47af9f6` @ 2025-04-16T20:38:16.488Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-zone](#T1124-zone) · **Configuration read** (catalog and report). SVCReady can collect time-zone information. Collection does not establish that the configured zone is accurate.

**HP SVCReady Jun 2022** · passage supported. Schlapfer, Patrick. (2022, June 6). A New Loader Gets Ready. Retrieved December 13, 2022.

Citation `relationship--9414386b-adbf-4117-ba5b-81a242714d83@2026-04-29T14:23:06.127Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · SVCReady: A New Loader Gets Ready \| HP Wolf Security.

121 parsed blocks · 1 topical · 1 selected for contextual review.
[Cited source](<https://threatresearch.ext.hp.com/svcready-a-new-loader-reveals-itself/>) · [Returned location](<https://threatresearch.ext.hp.com/svcready-a-new-loader-reveals-itself/>) · HTTP 200 · 2026-12-10T18:25:01.400382+00:00.
Edition SHA-256 · `955a4532f3533710ba65d24bce306bfe716f6d699bab0a2eed398df4a2316950`.

**Source reports** · The SVCReady report includes time zone among the host attributes the malware gathers.
MC warrant · supported · [T1124-zone](#T1124-zone) · elements m, Q. No named zone, numeric offset or physical location is reported.
Passage · /html[1]/body[1]/div[2]/div[2]/main[1]/div[1]/section[1]/article[1]/div[1]/div[2]/div[1]/div[1]/div[1]/div[4]/p[21] · normalized characters [0, 499) · `bb95f0a320cc6dcf21c8c55a` · parser atlas-html-blocks/1 · block SHA-256 `72d18e4553adfd7130a9d88b4995ce181c926e76c60bb828023915165ccdab20`.

<a id="relationship--17efbe51-6bd0-458f-98f3-f841b105d7bf"></a>
#### SystemBC · S9001

`relationship--17efbe51-6bd0-458f-98f3-f841b105d7bf` @ 2026-04-29T14:23:05.937Z · catalog only.

Subject revision · `malware--39643fb9-00c1-4a45-85e5-801a3f2665d1` @ 2026-04-23T03:17:29.350Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-artifact](#T1124-artifact) · **Time-bearing filename** (catalog). SystemBC creates a file whose name incorporates the device time. The persisted name provides the clearest reported postcondition.

Alternatives · The catalog does not independently describe source selection or timing confidence for the underlying read.

**TrumanKroll_SYSTEMBCServer_Jan2024** · unavailable. Truman, D. (2024, January 19). Inside the SYSTEMBC Command-and-Control Server. Retrieved June 18, 2025.

Citation `relationship--17efbe51-6bd0-458f-98f3-f841b105d7bf@2026-04-29T14:23:05.937Z/external_references/0` · 1 description marker(s).

Identity · HTTP 403. Observed title · —.

0 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://www.kroll.com/en/publications/cyber/inside-the-systembc-malware-server>) · [Returned location](<https://www.kroll.com/en/publications/cyber/inside-the-systembc-malware-server>) · HTTP 403 · 2026-12-10T18:25:01.514097+00:00.

<a id="relationship--0d2a66c5-fb8e-4cbb-9526-579b5c9c881c"></a>
#### T9000 · S0098

`relationship--0d2a66c5-fb8e-4cbb-9526-579b5c9c881c` @ 2026-04-29T14:23:05.921Z · report passage.

Subject revision · `malware--876f6a77-fbc5-4e13-ab1a-5611986730a3` @ 2025-04-25T14:43:55.595Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **Current time value** (catalog and report). T9000 gathers system time during installation.
- [T1124-transfer](#T1124-transfer) · **Time carried with data** (catalog and report). Beaconing the time is separately described. Installation is the context of the outbound field.

**Palo Alto T9000 Feb 2016** · passage supported. Grunzweig, J. and Miller-Osborn, J.. (2016, February 4). T9000: Advanced Modular Backdoor Uses Complex Anti-Analysis Techniques. Retrieved April 15, 2016.

Citation `relationship--0d2a66c5-fb8e-4cbb-9526-579b5c9c881c@2026-04-29T14:23:05.921Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · T9000: Advanced Modular Backdoor Uses Complex Anti-Analysis Techniques.

379 parsed blocks · 2 topical · 2 selected for contextual review.
[Cited source](<http://researchcenter.paloaltonetworks.com/2016/02/t9000-advanced-modular-backdoor-uses-complex-anti-analysis-techniques/>) · [Returned location](<https://unit42.paloaltonetworks.com/t9000-advanced-modular-backdoor-uses-complex-anti-analysis-techniques/>) · HTTP 200 · 2026-12-10T18:25:01.516869+00:00.
Edition SHA-256 · `41c64a4d2dbde2741c1154d45446fadf84703d7406b4b45d9b4d8cf4f8739fc2`.

**Source reports** · The T9000 analysis includes system time in its list of host data sent with initial reporting.
MC warrant · partial · [T1124-clock](#T1124-clock), [T1124-transfer](#T1124-transfer) · elements Q. The preceding Stage 4 paragraph supplies the sending context. A returned timestamp or receipt is unavailable.
Passage · /html[1]/body[1]/main[1]/section[2]/div[1]/div[1]/div[1]/div[1]/div[1]/ul[12]/li[2] · normalized characters [0, 11) · `53b8b43b3c5ef4d75eb8e8d1` · parser atlas-html-blocks/1 · block SHA-256 `d34649c074f832c70439c88bb64a962c534e8a0104135965a0b5cd38d4f213b5`.

<a id="relationship--08d7395b-b3e6-4ae2-be46-31347d1d5eaa"></a>
#### Taidoor · S0011

`relationship--08d7395b-b3e6-4ae2-be46-31347d1d5eaa` @ 2026-04-29T14:23:05.915Z · catalog only.

Subject revision · `malware--b143dfa4-e944-43ff-8429-bfffc308c517` @ 2024-04-10T22:36:03.362Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **System utility** (catalog). Taidoor can use two command-level routes to collect the same kind of system-time value.

**CISA MAR-10292089-1.v2 TAIDOOR August 2021** · attribution or scope challenged. CISA, FBI, DOD. (2021, August). MAR-10292089-1.v2 – Chinese Remote Access Trojan: TAIDOOR. Retrieved August 24, 2021.

Citation `relationship--08d7395b-b3e6-4ae2-be46-31347d1d5eaa@2026-04-29T14:23:05.915Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · MAR-10292089-1.v2 – Chinese Remote Access Trojan: TAIDOOR \| CISA.

290 parsed blocks · 1 topical · 1 selected for contextual review.
[Cited source](<https://us-cert.cisa.gov/ncas/analysis-reports/ar20-216a>) · [Returned location](<https://www.cisa.gov/news-events/analysis-reports/ar20-216a>) · HTTP 200 · 2026-12-10T18:25:01.621421+00:00.
Edition SHA-256 · `9872a1a7cc15a7c5e43492e83e65b459199258170b0eb50a60176641114b7834`.

**Scope challenge** · The selected Taidoor passage lists imported time functions in a sample. Imports support possible access to the interfaces. They cannot independently establish invocation or a captured clock reading.

<a id="relationship--bff9fc96-0b27-4c84-ad42-dcea53b907bf"></a>
#### TAINTEDSCRIBE · S0586

`relationship--bff9fc96-0b27-4c84-ad42-dcea53b907bf` @ 2026-04-29T14:23:06.188Z · catalog only.

Subject revision · `malware--7f4bbe05-1674-4087-8a16-8f1ad61b6152` @ 2025-04-25T14:43:52.174Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **System time interface** (catalog). TAINTEDSCRIBE can call a platform interface whose defined result is the current local time. The catalog explicitly identifies time discovery as its use.

Catalog qualification · Capability is supported. No individual call, returned value or subsequent use is established.

**CISA MAR-10288834-2.v1  TAINTEDSCRIBE MAY 2020** · no topic match in parsed blocks. USG. (2020, May 12). MAR-10288834-2.v1 – North Korean Trojan: TAINTEDSCRIBE. Retrieved March 5, 2021.

Citation `relationship--bff9fc96-0b27-4c84-ad42-dcea53b907bf@2026-04-29T14:23:06.188Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · MAR-10288834-2.v1 – North Korean Trojan: TAINTEDSCRIBE \| CISA.

8 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://us-cert.cisa.gov/ncas/analysis-reports/ar20-133b>) · [Returned location](<https://www.cisa.gov/news-events/analysis-reports/ar20-133b>) · HTTP 200 · 2026-12-10T18:25:01.780313+00:00.
Edition SHA-256 · `70dec9406a5cf6a4228bc5d07f69b0d57609ffac6a4b530157079b7be67e7326`.

<a id="relationship--5c160f0c-1c12-4ab0-bd6e-a30f8d5bc168"></a>
#### TajMahal · S0467

`relationship--5c160f0c-1c12-4ab0-bd6e-a30f8d5bc168` @ 2026-04-29T14:23:06.051Z · report passage.

Subject revision · `malware--b51797f7-57da-4210-b8ac-b8632ee75d70` @ 2025-04-25T14:44:28.616Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **Local time** (catalog and report). TajMahal can determine local time on a compromised host. The description gives no calendar comparison.
- [T1124-remote](#T1124-remote) · **The TajMahal module inventory describes checking a difference between local and internet time.** (report). The TajMahal module inventory describes checking a difference between local and internet time.

**Kaspersky TajMahal April 2019** · passage supported. GReAT. (2019, April 10). Project TajMahal – a sophisticated new APT framework. Retrieved October 14, 2019.

Citation `relationship--5c160f0c-1c12-4ab0-bd6e-a30f8d5bc168@2026-04-29T14:23:06.051Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · Project TajMahal – a sophisticated new APT framework \| Securelist.

125 parsed blocks · 2 topical · 2 selected for contextual review.
[Cited source](<https://securelist.com/project-tajmahal/90240/>) · [Returned location](<https://securelist.com/project-tajmahal/90240/>) · HTTP 200 · 2026-12-10T18:25:01.832852+00:00.
Edition SHA-256 · `3ba229587218d0709acd95151c282d212e450ec2d3b0febdd07912634c057227`.

**Source reports** · The TajMahal module inventory describes checking a difference between local and internet time.
MC warrant · partial · [T1124-clock](#T1124-clock), [T1124-remote](#T1124-remote) · elements m. Both time references participate in the check. The component table does not identify the internet authority or provide a result.
Passage · /html[1]/body[1]/main[1]/section[2]/div[1]/article[1]/div[1]/div[1]/div[1]/div[1]/div[1]/div[2]/div[1]/table[1]/tbody[1]/tr[19] · normalized characters [0, 115) · `791b67d26a857396601aaf3b` · parser atlas-html-blocks/1 · block SHA-256 `d3c352d8e5da8473eccdab10b8058ba2b8cd6b7af4366ac57f1ba4eb6228a455`.

<a id="relationship--f368f221-bcd5-400d-b350-83173de26423"></a>
#### The White Company · G0089

`relationship--f368f221-bcd5-400d-b350-83173de26423` @ 2026-07-31T18:47:59.916Z · catalog only.

Subject revision · `intrusion-set--6688d679-ccdb-4f12-abf6-c7545dd767a4` @ 2026-07-31T18:47:59.296Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **Calendar date** (catalog). The White Company checked the current host date. This supports the calendar-date subset without asserting time of day.

**Cylance Shaheen Nov 2018** · unavailable. Livelli, K, et al. (2018, November 12). Operation Shaheen. Retrieved May 1, 2019.

Citation `relationship--f368f221-bcd5-400d-b350-83173de26423@2026-07-31T18:47:59.916Z/external_references/0` · 1 description marker(s).

Identity · redirect outside bibliography/publisher HTTPS scope. Observed title · —.

0 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://www.cylance.com/content/dam/cylance-web/en-us/resources/knowledge-center/resource-library/reports/WhiteCompanyOperationShaheenReport.pdf?_ga=2.161661948.1943296560.1555683782-1066572390.1555511517>) · [Returned location](<https://www.cylance.com/content/dam/cylance-web/en-us/resources/knowledge-center/resource-library/reports/WhiteCompanyOperationShaheenReport.pdf?_ga=2.161661948.1943296560.1555683782-1066572390.1555511517>) · HTTP 301 · 2026-12-10T18:25:02.257217+00:00.

<a id="relationship--1a192f9a-d515-4d5c-9c52-e904bac96f61"></a>
#### Torisma · S0678

`relationship--1a192f9a-d515-4d5c-9c52-e904bac96f61` @ 2026-04-29T14:23:05.940Z · catalog only.

Subject revision · `malware--0715560d-4299-4e84-9e20-6e80ab57e4f2` @ 2024-04-10T22:31:28.094Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **Current time value** (catalog). Torisma can collect current time on a victim machine. No downstream object or use is identified.

**McAfee Lazarus Nov 2020** · unavailable. Beek, C. (2020, November 5). Operation North Star: Behind The Scenes. Retrieved December 20, 2021.

Citation `relationship--1a192f9a-d515-4d5c-9c52-e904bac96f61@2026-04-29T14:23:05.940Z/external_references/0` · 1 description marker(s).

Identity · curl 92: curl: (92) HTTP/2 stream 1 was not closed cleanly: INTERNAL_ERROR (err 2). Observed title · —.

0 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://www.mcafee.com/blogs/other-blogs/mcafee-labs/operation-north-star-behind-the-scenes/>) · [Returned location](<https://www.mcafee.com/blogs/other-blogs/mcafee-labs/operation-north-star-behind-the-scenes/>) · HTTP unavailable · 2026-12-10T18:25:02.257304+00:00.

<a id="relationship--87b74ba7-99c4-464c-86d2-1dd8c8b578b1"></a>
#### Turla · G0010

`relationship--87b74ba7-99c4-464c-86d2-1dd8c8b578b1` @ 2026-07-31T18:48:04.095Z · catalog only.

Subject revision · `intrusion-set--7a19ecb1-3c65-4de3-a230-993516aed6a6` @ 2026-07-31T18:48:02.956Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **System utility** (catalog). Turla's check-in survey uses a command to discover system time. Check-in describes the occasion, not proof that the time was transmitted.

**Kaspersky Turla** · identity open. Kaspersky Lab's Global Research and Analysis Team. (2014, August 7). The Epic Turla Operation: Solving some of the mysteries of Snake/Uroburos. Retrieved December 11, 2014.

Citation `relationship--87b74ba7-99c4-464c-86d2-1dd8c8b578b1@2026-07-31T18:48:04.095Z/external_references/0` · 1 description marker(s).

Identity · observed title differs from bibliography. Observed title · The Epic Turla Operation \| Securelist.

332 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://securelist.com/the-epic-turla-operation/65545/>) · [Returned location](<https://securelist.com/the-epic-turla-operation/65545/>) · HTTP 200 · 2026-12-10T18:24:53.743882+00:00.
Edition SHA-256 · `7fcd6db9863f53069ae7cd59f4b251de2f5e94c3c6f3dad6931cc49af7d272cd`.

<a id="relationship--be91925a-6d23-4d1d-a2e6-862ff823e010"></a>
#### UNC3886 · G1048

`relationship--be91925a-6d23-4d1d-a2e6-862ff823e010` @ 2026-07-31T18:47:54.138Z · catalog only.

Subject revision · `intrusion-set--461b8e25-8f4a-4ea2-a4a8-e39df7ce6630` @ 2026-07-31T18:47:52.855Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **Scripting interface** (catalog). UNC3886 used installation scripts to collect time on targeted virtualization hosts. Platform and lifecycle context distinguish this implementation.

**Google Cloud Threat Intelligence VMWare ESXi Zero-Day 2023** · unavailable. Alexander Marvi, Brad Slaybaugh, Ron Craft, and Rufus Brown. (2023, June 13). VMware ESXi Zero-Day Used by Chinese Espionage Actor to Perform Privileged Guest Operations on Compromised Hypervisors. Retrieved March 26, 2025.

Citation `relationship--be91925a-6d23-4d1d-a2e6-862ff823e010@2026-07-31T18:47:54.138Z/external_references/0` · 1 description marker(s).

Identity · curl 56: curl: (56) Failure writing output to destination, passed 1186 returned 0. Observed title · —.

0 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://cloud.google.com/blog/topics/threat-intelligence/vmware-esxi-zero-day-bypass/>) · [Returned location](<https://cloud.google.com/blog/topics/threat-intelligence/vmware-esxi-zero-day-bypass/>) · HTTP 301 · 2026-12-10T18:25:02.268845+00:00.

<a id="relationship--242236fe-a0b6-4cf0-b604-beb57ce9925a"></a>
#### UPPERCUT · S0275

`relationship--242236fe-a0b6-4cf0-b604-beb57ce9925a` @ 2026-04-29T14:23:05.955Z · catalog only.

Subject revision · `malware--fb4e3792-e915-4fdd-a9cd-92dfa2ace7aa` @ 2026-05-12T15:12:00.740Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-zone](#T1124-zone) · **Configuration read** (catalog). UPPERCUT can obtain a victim machine's zone configuration.
- [T1124-clock](#T1124-clock) · **Host timestamp** (catalog). A separate current timestamp is explicitly present in the same capability description.

**FireEye APT10 Sept 2018** · identity open. Matsuda, A., Muhammad I. (2018, September 13). APT10 Targeting Japanese Corporations Using Updated TTPs. Retrieved September 17, 2018.

Citation `relationship--242236fe-a0b6-4cf0-b604-beb57ce9925a@2026-04-29T14:23:05.955Z/external_references/0` · 1 description marker(s).

Identity · observed title differs from bibliography. Observed title · Mandiant Cybersecurity Consulting \| Google Cloud.

847 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://www.fireeye.com/blog/threat-research/2018/09/apt10-targeting-japanese-corporations-using-updated-ttps.html>) · [Returned location](<https://cloud.google.com/security/mandiant>) · HTTP 200 · 2026-12-10T18:25:02.389720+00:00.
Edition SHA-256 · `865a649c4964ac53be30fa061842dc277a9a9a9646033ae8bf167062b812cd4f`.

<a id="relationship--80d83fb7-2511-43cc-833a-6be1825a41ed"></a>
#### Vidar · S9050

`relationship--80d83fb7-2511-43cc-833a-6be1825a41ed` @ 2026-09-11T19:39:35.553Z · catalog only.

Subject revision · `malware--947119be-4875-49aa-8247-776c34233063` @ 2026-09-23T18:54:28.219Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **System time interface** (catalog). Vidar's reported platform interface retrieves the host date-time value. File-time representation does not imply a file event.

**Cyfirma_Vidar_June2024** · no topic match in parsed blocks. CYFIRMA. (2024, June 3). Vidar Stealer: An In-depth Analysis of an Information-Stealing Malware. Retrieved August 13, 2026.

Citation `relationship--80d83fb7-2511-43cc-833a-6be1825a41ed@2026-09-11T19:39:35.553Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · Vidar Stealer: An In-depth Analysis of an Information-Stealing Malware - CYFIRMA.

120 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://www.cyfirma.com/research/vidar-stealer-an-in-depth-analysis-of-an-information-stealing-malware/>) · [Returned location](<https://www.cyfirma.com/research/vidar-stealer-an-in-depth-analysis-of-an-information-stealing-malware/>) · HTTP 200 · 2026-12-10T18:25:02.397759+00:00.
Edition SHA-256 · `784151d666677263aabf5982ab83ae73c38b31f3ebef3db3a2fb7e7a459cf4e1`.

<a id="relationship--3e0fc6a8-83df-41da-ac13-0e37e4cfe89f"></a>
#### Volt Typhoon · G1017

`relationship--3e0fc6a8-83df-41da-ac13-0e37e4cfe89f` @ 2026-07-31T18:47:40.048Z · report passage.

Subject revision · `intrusion-set--174279b4-399f-4ddb-966e-5efedd1dd5f2` @ 2026-07-31T18:47:38.941Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-zone](#T1124-zone) · **Configuration read** (catalog and report). Volt Typhoon is attributed obtaining system time-zone information. The entry offers no location or schedule verdict.

**CISA AA24-038A PRC Critical Infrastructure February 2024** · passage supported. CISA et al.. (2024, February 7). PRC State-Sponsored Actors Compromise and Maintain Persistent Access to U.S. Critical Infrastructure. Retrieved May 15, 2024.

Citation `relationship--3e0fc6a8-83df-41da-ac13-0e37e4cfe89f@2026-07-31T18:47:40.048Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · Co-Authored by: TLP:CLEAR Product ID: AA24-038A February 7, 2024 PRC State-Sponsored Actors Compromise and Maintain Persistent Access to U.S. Critical Infrastructure This document .

306 parsed blocks · 3 topical · 3 selected for contextual review.
[Cited source](<https://www.cisa.gov/sites/default/files/2024-03/aa24-038a_csa_prc_state_sponsored_actors_compromise_us_critical_infrastructure_3.pdf>) · [Returned location](<https://www.cisa.gov/sites/default/files/2024-03/aa24-038a_csa_prc_state_sponsored_actors_compromise_us_critical_infrastructure_3.pdf>) · HTTP 200 · 2026-12-10T18:25:02.580264+00:00.
Edition SHA-256 · `f90e5d955b131306453a7c2ced1efcf0618d3e0dfd6c6c181262319fab63339b`.

**Source reports** · The joint advisory explicitly attributes obtaining a victim's system time zone to Volt Typhoon.
MC warrant · partial · [T1124-zone](#T1124-zone) · elements m, Q. The evidence is the advisory's ATT&amp;CK crosswalk. It does not supply a specific command result.
Passage · page 43, paragraph 6 · normalized characters [0, 83) · `b31c126cc56fda2eaf7a1841` · parser atlas-pdf-native/1 · block SHA-256 `596a5fe1478192539a68b6445f77c0711ed56911658e45097f707cafcc5914f4`.

<a id="relationship--ff019484-a6dc-4250-a9eb-9094f5c9d30f"></a>
#### WindTail · S0466

`relationship--ff019484-a6dc-4250-a9eb-9094f5c9d30f` @ 2026-04-29T14:23:06.271Z · catalog only.

Subject revision · `malware--0d1f9f5b-11ea-42c3-b5f4-63cce0122541` @ 2024-11-17T14:15:51.851Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **Date and time value** (catalog). WindTail can generate a current date-time representation. The reference clock and formatting method are open.

**objective-see windtail1 dec 2018** · unavailable. Wardle, Patrick. (2018, December 20). Middle East Cyber-Espionage analyzing WindShift's implant: OSX.WindTail (part 1). Retrieved October 3, 2019.

Citation `relationship--ff019484-a6dc-4250-a9eb-9094f5c9d30f@2026-04-29T14:23:06.271Z/external_references/0` · 1 description marker(s).

Identity · redirect outside bibliography/publisher HTTPS scope. Observed title · —.

0 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://objective-see.com/blog/blog_0x3B.html>) · [Returned location](<https://objective-see.com/blog/blog_0x3B.html>) · HTTP 301 · 2026-12-10T18:25:02.585651+00:00.

<a id="relationship--07eea18c-048c-4187-a6f1-ca97e9bfc846"></a>
#### Zebrocy · S0251

`relationship--07eea18c-048c-4187-a6f1-ca97e9bfc846` @ 2026-04-29T14:23:05.914Z · report passage.

Subject revision · `malware--a4f57468-fbd5-49e4-8476-52088220b92d` @ 2025-10-22T02:49:35.030Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-zone](#T1124-zone) · **Configuration read** (catalog and report). Zebrocy gathers the current system time zone.
- [T1124-clock](#T1124-clock) · **Calendar date** (catalog and report). It also gathers date information, a separate calendar field that the zone setting alone cannot supply.

**ESET Zebrocy Nov 2018** · passage supported. ESET. (2018, November 20). Sednit: What’s going on with Zebrocy?. Retrieved February 12, 2019.

Citation `relationship--07eea18c-048c-4187-a6f1-ca97e9bfc846@2026-04-29T14:23:05.914Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · Sednit: What’s going on with Zebrocy?.

114 parsed blocks · 2 topical · 2 selected for contextual review.
[Cited source](<https://www.welivesecurity.com/2018/11/20/sednit-whats-going-zebrocy/>) · [Returned location](<https://www.eset.com/blog/en/research/sednit-whats-going-zebrocy/>) · HTTP 200 · 2026-12-10T18:25:02.850888+00:00.
Edition SHA-256 · `a3f261723d01845b0a46f3b10adbe5cce3f57710bbb183dfd6b865cf1381d70d`.

**Source reports** · ESET lists the current time zone among the system information collected by the MSIL downloader in its Zebrocy analysis.
MC warrant · supported · [T1124-zone](#T1124-zone) · elements Q. Attribution is limited to the named downloader variant. The clock and zone configuration source are unspecified.
Passage · /html[1]/body[1]/div[1]/div[1]/div[1]/div[1]/div[1]/div[2]/ul[2]/li[7] · normalized characters [0, 17) · `2ac30492d80a797dc00a9e7d` · parser atlas-html-blocks/1 · block SHA-256 `63e9f8b480c57e5a9c8d7fac0c9d651316da77a9d9e768680470375655d71617`.

**Source reports** · ESET separately lists current date among the fields in the same Zebrocy downloader analysis.
MC warrant · supported · [T1124-clock](#T1124-clock) · elements Q. The item specifies a date. It does not establish time of day.
Passage · /html[1]/body[1]/div[1]/div[1]/div[1]/div[1]/div[1]/div[2]/ul[2]/li[8] · normalized characters [0, 12) · `0b8245aaf6c379f54c8c57c4` · parser atlas-html-blocks/1 · block SHA-256 `bff8a41aabc125cd4eba07bb0bd884a41f86b4abd0ce417e1861fe85eab3fbf3`.

**CISA Zebrocy Oct 2020** · identity open. CISA. (2020, October 29). Malware Analysis Report (AR20-303B). Retrieved December 9, 2020.

Citation `relationship--07eea18c-048c-4187-a6f1-ca97e9bfc846@2026-04-29T14:23:05.914Z/external_references/1` · 1 description marker(s).

Identity · observed title differs from bibliography. Observed title · MAR-10310246-1.v1 – ZEBROCY Backdoor \| CISA.

121 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://us-cert.cisa.gov/ncas/analysis-reports/ar20-303b>) · [Returned location](<https://www.cisa.gov/news-events/analysis-reports/ar20-303b>) · HTTP 200 · 2026-12-10T18:25:02.850973+00:00.
Edition SHA-256 · `a5ad2c54251414be522d46f50f99a9d4035d0a4b375c9c862e4e0e8233a9eebd`.

<a id="relationship--9494b0d8-26d9-48ae-8dd1-c9d8966b23a0"></a>
#### Zeus Panda · S0330

`relationship--9494b0d8-26d9-48ae-8dd1-c9d8966b23a0` @ 2026-04-29T14:23:06.128Z · catalog only.

Subject revision · `malware--198db886-47af-4f4c-bff5-11b891f85946` @ 2024-04-10T20:31:00.234Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **UTC time value** (catalog). Zeus Panda obtains current UTC system time.
- [T1124-transfer](#T1124-transfer) · **Time carried with data** (catalog). The row also describes returning that UTC value to a remote system. Receipt and accuracy remain unknown.

**GDATA Zeus Panda June 2017** · unavailable. Ebach, L. (2017, June 22). Analysis Results of Zeus.Variant.Panda. Retrieved November 5, 2018.

Citation `relationship--9494b0d8-26d9-48ae-8dd1-c9d8966b23a0@2026-04-29T14:23:06.128Z/external_references/0` · 1 description marker(s).

Identity · redirect outside bibliography/publisher HTTPS scope. Observed title · —.

0 parsed blocks · 0 topical · 0 selected for contextual review.
[Cited source](<https://cyberwtf.files.wordpress.com/2017/07/panda-whitepaper.pdf>) · [Returned location](<https://cyberwtf.files.wordpress.com/2017/07/panda-whitepaper.pdf>) · HTTP 302 · 2026-12-10T18:25:02.874240+00:00.

<a id="relationship--576c98f3-5753-4242-a5e3-7c0f769c27a1"></a>
#### ZIRCONIUM · G0128

`relationship--576c98f3-5753-4242-a5e3-7c0f769c27a1` @ 2026-07-31T18:47:52.233Z · report passage.

Subject revision · `intrusion-set--4283ae19-69c7-4347-a35e-b56f08eb660b` @ 2026-07-31T18:47:51.321Z. Technique revision · `attack-pattern--f3c544dc-673c-4ef3-accb-53229f1ae077` @ 2026-09-11T19:39:36.116Z.

- [T1124-clock](#T1124-clock) · **Software-mediated read** (catalog and report). ZIRCONIUM used a tool to capture time on a compromised host. Registration is named as its objective.

Alternatives · Transmission or a successful registration is a further state change that requires separate evidence.

**Zscaler APT31 Covid-19 October 2020** · passage supported. Singh, S. and Antil, S. (2020, October 27). APT-31 Leverages COVID-19 Vaccine Theme and Abuses Legitimate Online Services. Retrieved March 24, 2021.

Citation `relationship--576c98f3-5753-4242-a5e3-7c0f769c27a1@2026-07-31T18:47:52.233Z/external_references/0` · 1 description marker(s).

Identity · bibliography title in document title or PDF opening. Observed title · APT-31 Leverages COVID-19 Vaccine Theme \| Zscaler Blog.

534 parsed blocks · 2 topical · 2 selected for contextual review.
[Cited source](<https://www.zscaler.com/blogs/security-research/apt-31-leverages-covid-19-vaccine-theme-and-abuses-legitimate-online>) · [Returned location](<https://www.zscaler.com/blogs/security-research/apt-31-leverages-covid-19-vaccine-theme-and-abuses-legitimate-online>) · HTTP 200 · 2026-12-10T18:25:03.125735+00:00.
Edition SHA-256 · `65ff5350c5ba64146bad5b607d63d98989b4aa08bb31c17a95cf8c0ed5357e3c`.

**Source reports** · The APT-31 report lists a current timestamp among values collected by its analyzed component for registration.
MC warrant · partial · [T1124-clock](#T1124-clock) · elements Q. The catalog lists APT31 as an alias of ZIRCONIUM. The time's inclusion among collected fields does not establish successful registration.
Passage · /html[1]/body[1]/div[1]/div[1]/div[1]/main[1]/div[1]/div[9]/div[1]/div[1]/div[1]/div[1]/div[1]/div[1]/p[73] · normalized characters [0, 45) · `dafd33b1a0e531becfaf6cbf` · parser atlas-html-blocks/1 · block SHA-256 `13952b7c597ee2293e353ab6a8dc53f5d0732a1d3ef6b53eaae1b5623ca75b98`.

## Method and limitations

Each literal procedure citation URL was queued once across techniques, with HTTP references requested over HTTPS. The acquisition ledger records redirects, unavailable targets and content digests. Parsed editions are keyed by byte digest. Title checks used the bibliography and a document heading, page title or PDF opening.

Literal review terms or the saved technique screen rank up to four blocks per matched citation, plus any recorded rereads. Analysts assign tags. Candidate matches never assign a maneuver. Element lists belong to the passage as a whole when it supports several tags.

Source coverage is bounded by access, title checks, native text and candidate selection. Open identities, scanned pages, figures, out-of-window passages, missing citations and unsupported attributions can conceal material evidence. Recall, independent human adjudication and formal MC conformance are unmeasured.

The fragment profile uses MC-SPEC 0.4.20 §§4.1–4.3, mc-core 0.4.20.2 and the separate 0.5.0-alpha.2 vocabulary. These are proposed schematic cores. The reference atlas supplied the analytical structure, while this roster determined the number of groups. No paid services were used.

[Pinned Enterprise STIX source](https://raw.githubusercontent.com/mitre-attack/attack-stix-data/f59b03ecf828579d5f9e93683ce25b7e2e5fd9d7/enterprise-attack/enterprise-attack-20.1.json). Bundle SHA-256 `539a843a7b53ed9749740b2123dddae3726b1a4831841c32aca740b011b910b5`.
