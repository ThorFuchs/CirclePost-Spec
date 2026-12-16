# CDA — Prior art and architecture inspiration

**Date:** 2026-12-04
**Status:** Informative design rationale and historical attribution, not a normative protocol dependency, interoperability claim, security qualification, patent search or freedom-to-operate opinion.
**Owner direction:** record Groove and Lotus Notes as explicit prior art, including in the CDA specification's informative bibliography. This record complements [Scale-to-Scope](SCALE-TO-SCOPE.md), [CR-W02 owner decision](CR-W02-OWNER-DECISION.md) and [I01 impact and integration](CR-W02-I01/IMPACT-AND-INTEGRATION.md).
**Baseline:** 153b078d1fb82989b116d1bb3b8216f9c8b97b2c, tree 24b51914fa2287c3ee5874b46e68444e1809fd5e. The immutable SCR14 review input remains 7347b56936b9cdb1ce659cc2d55d05d6521e6974. This update changes only the informative bibliography and this review note. Do not mix it into Track B's blind input or promote it to a new obligation.

## 1. Historical lineage

Lotus Notes and Microsoft Office Groove are explicit historical architectural precedents. Notes' replicated applications permitted local work and later synchronization. The current HCL Notes documentation describes making a server-hosted application available offline, maintaining local replicas, and resolving concurrent document edits. The Domino documentation describes replication history as an aid to incremental transfer. This is a continuation of the Notes product lineage, not a claim that every feature existed in its original release or that Notes had CDA's current security model.

Groove 2007 offered locally held shared workspaces, client-to-client communication and a relay for encrypted temporary updates when other endpoints were unreachable. Microsoft described local and network encryption, independently installed clients, and additional management services. Its documented protocol family included Groove Dynamics for sequencing distributed operations, RDB Commands for shared database changes, and SSTP/HTTP encapsulation for transport. CDA is inspired by the separation of local collaboration state and relay-assisted communication, not by compatibility with those formats or their cryptography.

The January 2007 TechNet article's indexed page 61 describes a 21-day inactivity cutoff for automatic workspace synchronization, with reinvitation and a fresh workspace copy preferred afterwards. This is an inactivity/catch-up rule, not a universal relay retention period. The indexed page text was available, but the original full PDF could not be reopened in this research environment. Treat the number as a historical illustration, not a normative input. CDA does not adopt 21 days or transfer whole workspaces automatically.

Microsoft's 2018 end-of-support announcement for Groove Server 2010 (support ended 13 October 2020) explicitly positioned the cloud and widely available connectivity as the preferred direction. This supports a historical shift in mainstream collaboration products; it does not prove that local replication disappeared or that Groove was objectively superior for all workloads. The 2019 Local-First Software paper articulates a modern synthesis of offline usability, local primary data ownership and convenient collaboration. Modern local-first engines such as Automerge show that this architecture remains an active area of engineering.

## 2. Comparison and architectural boundaries

| Precedent | Relevant idea | CDA design consequence and distinction |
|---|---|---|
| Lotus Notes / Domino | Local replicas, incremental exchange, explicit document conflicts | Local application ownership, domain-specific provenance/merge, not generic replication or server-owned application data |
| Groove / SharePoint Workspace | Peer workspaces, relay-assisted encrypted store-and-forward, bounded catch-up | Small scoped Circles, opaque temporary transport, controlled fresh formation on unrecoverable history loss; no Groove accounts, management server, custom crypto or distributed Dynamics implementation |
| Syncthing | Authenticated encrypted device-to-device sessions through optional relay | A relay need not decrypt data; live session forwarding is not CDA's asynchronous retained common log |
| Resilio Sync | Direct connection with encrypted relay fallback | Minimal relay and separation from file ownership; its documented relay forwarding does not persist files, unlike CDA's bounded retained log |
| Briar Mailbox | Encrypted message buffering while endpoints are offline | A small intermediary can enable asynchronous exchange; no requirement for Briar's routing/privacy model or a new mailbox/Welcome endpoint |
| Local-first / Automerge | Local primary copies, offline edits, sync and application data merging | Useful application-layer reference; no CRDT requirement or general merge engine in CDA |
| RFC 9750 sections 2.2, 5.2, 5.2.1, 8.4.2 | Abstract delivery/authentication services, strongly consistent ordering option, partial detectability of malicious service behavior | RFC-based MLS plus an opaque conditional ordered log; direct local trust and no provider-side key-directory requirement in this candidate |

Current CDA has an immutable roster of 2–8 Members and one endpoint per Member. It does NOT implement dynamic Add/Remove on an existing active Circle. New membership composition requires fresh formation under the existing product contract. Key separation and secure membership transitions are inspired by historical systems but use qualified MLS and existing CDA profile rules. Historical remote removal/deletion behavior is not a CDA guarantee: no remote recall or erasure of already held peer copies. An encrypted transport record is not a generic Groove delta or a document merge instruction. The conforming Provider is authoritative for the order of its bounded transport log, not for ownership, authorship, reconciliation or persistence of the application's information. The log does not guarantee delivery, uptime, universal broadcast consistency or detection of all withholding.

## 3. Scale-to-scope consequences

| Wave | Informative takeaway |
|---|---|
| CR-W01 | Local durable intent and bounded exact retries; no endless recovery of old transport or reuse of cryptographic state. |
| CR-W02 / I01 | Relay as a replaceable service, not an application backup; ratified qualified trusted-platform fail-stop target, stable advertised retention/resources, explicit fresh Circle and user-authorized application resync. Keep the agreed security assumptions and ordinary service guarantees; no automatic recovery of uncertain same-Circle state. |
| CR-W03 | Evidence scopes reflect the actual transport/client capability; no generic certification bureaucracy or vacuous pass. |
| CR-W04 | Existing scoped key lifecycle and fixed-roster MLS rules, not custom membership/rekey protocol or automatic remote wipe. |
| CR-W05 | Optimize the two-person journey first; qualify the full existing 2–8 scope before advertising it; no general workspace or carrier platform. |
| CR-W06 | Offline usability through Pull; optional Push is a hint, not an authoritative state or mandatory presence service. |
| CR-W07 | Test observable privacy restrictions and disclose metadata/availability limits; no absolute anonymity or universal consistency claim. |
| CR-W08 | Qualify a real standard MLS engine and local durable transactions; domain merge belongs outside CDA. |

## 4. Informative text for the coordinated successor introduction (I01-B)

Proposed editorial paragraph, not a change to the current normative source:

> CDA takes architectural inspiration from the replicated application model of Lotus Notes and the decentralized, relay-assisted workspaces of Microsoft Office Groove. It follows the local-first separation of primary endpoint information from collaboration infrastructure. CDA is not a general replicated database or workspace platform: it provides a bounded, authenticated, ordered transport for opaque end-to-end protected records. Application-level ownership, conflict handling and explicit resynchronization remain outside the transport protocol. Cryptographic and interoperability requirements are defined by the applicable CDA profiles and referenced standards, not by these historical systems.

The publication inventory now lists GROOVE-2007, GROOVE-PROTOCOLS, NOTES-REPLICATION, NOTES-CONFLICTS and LOCAL-FIRST-2019 as informative references. Do not silently add an inventoried source clause to historical SCR14; incorporate the paragraph during the already planned coordinated source migration with explicit source-binding conservation. No current normative, schema, runtime, manifest or case change is implied.

## 5. Source register

Primary/maintainer sources checked 2026-12-04; source claims are paraphrased, architectural conclusions are our analysis.

- [GROOVE-2007] Microsoft Office Groove 2007 — decentralized workspaces and encrypted store-and-forward relay (MSDN Magazine, May 2007): https://learn.microsoft.com/en-us/archive/msdn-magazine/2007/may/help-teams-collaborate-with-web-services-and-groove-2007
- [GROOVE-PROTOCOLS] Microsoft Groove and SharePoint Workspace system — Protocol Summary [MS-GRVPROT]: https://learn.microsoft.com/en-us/openspecs/office_protocols/ms-grvprot/e6f46063-56dd-46f6-a5d3-bf2bc206aa33
- [NOTES-REPLICATION] Lotus Notes architecture (continued in HCL Notes) — local replicas and replication: https://help.hcl-software.com/notes/14.5.1/client/rep_create_replica_local_t.html
- [NOTES-CONFLICTS] Lotus Notes architecture (continued in HCL Notes) — replication and save conflicts: https://help.hcl-software.com/notes/12.0.2/client/rep_save_conflicts_t.html
- [LOCAL-FIRST-2019] Kleppmann et al., Local-First Software: You Own Your Data, in spite of the Cloud (Onward! 2019): https://www.inkandswitch.com/essay/local-first/
- [GROOVE-TECHNET] Microsoft TechNet Magazine, January 2007, p. 61, indexed extract on delta queues and 21-day inactivity: https://download.microsoft.com/documents/uk/technet/downloads/technetmagazine/issue3/58_63_groove_solutions.pdf#page=4 . Full PDF access failed on recheck; do not infer general relay retention from this extract.
- [GROOVE-EOS] Microsoft, The world has changed since 2010, end of support for Groove 2010 products: https://techcommunity.microsoft.com/blog/spblog/the-world-has-changed-since-2010-end-of-support-for-groove-2010-products/269626
- [NOTES-HISTORY] HCL Domino Designer, The database replication history: https://www.help.hcl-software.com/dom_designer/14.5.1/basic/H_ABOUT_REPLICATION_HISTORY.html
- [SYNCTHING-RELAY] Syncthing Relay Protocol v1: https://docs.syncthing.net/specs/relay-v1.html
- [RESILIO-RELAY] Resilio Sync, What is a Relay Server?: https://help.resilio.com/hc/en-us/articles/204754779-What-is-a-Relay-Server
- [BRIAR-MAILBOX] Briar Mailbox project: https://code.briarproject.org/briar/briar-mailbox
- [AUTOMERGE] Automerge introduction: https://automerge.org/docs/hello/
- [RFC9750] The Messaging Layer Security (MLS) Architecture, April 2025: https://www.rfc-editor.org/rfc/rfc9750.html

No historical protocol implementation or third-party text has been incorporated into CDA. Attribution is not a claim of endorsement, license clearance, legal novelty or FTO. Existing AC-F014/publication rights, independent review, actual evidence, CR-02/CFW13 and freeze gates remain open.
