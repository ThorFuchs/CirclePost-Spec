# CP-E14: Content envelope for application messages

**Status:** IN FORCE, 2026-12-30. Owner approval: "Ja, das passt prima so" (2026-12-30), in answer to the request to read this proposal and say whether it is accepted. Before that the owner had chosen to have it written (decision card, option "Optional in den Standard").

**Classification:** new optional client profile and one clarification for every client. No route, schema, OpenAPI, status code, limit, signature, record format or conformance case changes. Edition unchanged: **0.1.0-draft.23**.

**Origin:** planning of an application that sends more than chat text through a Circle.

## 1. Finding

A record carries opaque application data, and CP-MLS-001 §3 leaves its encoding to the application. That is right for the Delivery Service, but it leaves two gaps for clients:

- **No common marker.** A client cannot tell which kind and version of content it received. The demo chats of CirclePost-SDK have their own form, `{"v":1,"type":"text","text":"…"}`. Every further application would invent another one, and two forms can look alike.
- **No stated consequence.** The text does not say what a client does with an authenticated message whose content it does not know. CP-MLS-001 §5 lists "unsupported type" among the failures that block the log. It means the MLS content type, but a reader could apply it to application content. One message from a newer version of an application would then stop the Circle for older ones.

## 2. Text

### 2.1 New file `spec/profiles/CP-CE-001-content-envelope.md`

Lines in bold on their own are headings in the file.

> **CP-CE-001 — Content envelope**
>
> **Status:** Normative profile, optional for clients, frozen with this edition; it changes only through numbered errata. Independent review open. Not a qualification.  
> **Version:** 1.0-draft.1  
> **Date:** 2026-12-30
>
> **1. Scope**
>
> This optional client profile defines a small JSON object around the content of an application message. It tells the receiving application what kind of content it holds. The envelope is MLS application data and exists only inside the encryption. It changes no Append, record, signature, authenticated_data or limit.
>
> The Delivery Service takes no part. It MUST NOT parse, require, advertise or report the envelope, and no capability or feature name exists for it. A client that does not implement this profile stays conforming, and its application data stays opaque bytes of its own choice.
>
> The meaning of an application's content, and who may change it, is outside CirclePost.
>
> **2. Format**
>
> One application message holds exactly one envelope and nothing else. The envelope is a JSON object with exactly these four members, in any order:
>
> | Member | Value |
> |---|---|
> | `format` | the string `circlepost-content/1` |
> | `type` | the kind of content, a name under §3 |
> | `version` | the version of this kind, an integer 1..9007199254740991 |
> | `body` | a JSON object; its members are defined by `type` and `version` |
>
> The bytes MUST be one JSON value under RFC 8259 and RFC 7493 with these bounds:
>
> - UTF-8 without a byte order mark, without invalid UTF-8 and without unpaired surrogate escapes;
> - no duplicate member names in any object, compared after unescaping;
> - every number is a canonical integer in -9007199254740991..9007199254740991, without fraction, exponent or negative zero; an application writes other numbers as strings;
> - at most 32 nested levels of objects and arrays, the envelope object being the first;
> - no bytes after the value other than JSON whitespace.
>
> A sender SHOULD write no unneeded whitespace. The protected record keeps the size limit of CP-MLS-001 §3. This profile defines no splitting of content over several messages. An application that finds its content too large MUST NOT send it and SHOULD say so before it prepares a record.
>
> Binary data in `body` is a string in unpadded base64url. It suits small values. This profile defines no transfer of files.
>
> **3. Names of types**
>
> A `type` has 3 to 128 characters and at least two labels separated by dots. A label has lowercase ASCII letters, digits and single inner hyphens; the first character of the name is a letter.
>
> An application uses the reversed form of a domain name under its control, followed by at least one label of its own, for example `org.example.notes.entry`. There is no registry. Names that begin with `circlepost.` are reserved for this specification.
>
> A change that a receiver of the present version would misread needs a new `version` or a new `type`.
>
> **4. The type circlepost.text**
>
> `circlepost.text` in version 1 is plain text for people to read. Its `body` has exactly one member, `text`, a nonempty string. A client that implements this profile SHOULD support it.
>
> **5. What the envelope leaves out**
>
> The sender, the Circle, the MessageID, the sequence and the time of storage come only from the verified log entry under CP-MLS-001 §§3 and 5 and CP-0001 §6.2. A sender MUST NOT add them as members of the envelope. If `body` holds similar values, such as the time an entry was written, they are statements of the sender and MUST NOT replace the verified ones.
>
> A MessageID is no lasting identity of content, because a new attempt after proven nonacceptance uses a fresh one. An application that needs such an identity puts its own into `body`.
>
> **6. Receiving**
>
> A client reads an envelope only after the complete MLS verification of CP-MLS-001 §5. The result is one of three:
>
> - *supported*: the envelope is valid, and the application supports its `type` and `version`;
> - *unsupported*: the envelope is valid, but the application does not support its `type` or `version`, or `body` breaks the rules of that type;
> - *not an envelope*: the bytes break §2 or §3.
>
> In the last two cases the client MUST NOT guess the meaning or present the content as text. It MUST record an explicit disposition and continue with the next log entry: the content neither blocks the cursor nor stops later sends. It SHOULD tell the person that a message could not be shown, and SHOULD keep the exact bytes of unsupported content, so that a later version of the application can read them. An application MAY treat bytes that are not an envelope under an earlier format of its own.
>
> This profile defines no automatic answer to a message. CP-DR-001 is unchanged.
>
> **7. Security**
>
> A valid envelope proves nothing about permission. MLS authenticates the Member that sent it; whether that Member may do what `body` asks is a decision of the application. Received content is untrusted input: a client applies the bounds of §2 before it builds larger structures from it.
>
> `type` and `version` are encrypted with the content. The size of the record stays visible to the Delivery Service; padding remains a local choice under CP-MLS-001 §3.

### 2.2 `spec/profiles/CP-MLS-001-circle-mls-profile.md`, §5

Old:

```markdown
- Future epoch, bad framing, unsupported type, invalid current-epoch authentication/AAD/sender/profile,
```

New:

```markdown
- Application data that passed this verification but whose content the application does not support is not a failure under this section. Record an explicit disposition and advance the cursor as for any integrated message. [CP-CE-001](CP-CE-001-content-envelope.md) defines an optional envelope that names the kind of content.
- Future epoch, bad framing, unsupported MLS content type, invalid current-epoch authentication/AAD/sender/profile,
```

The rest of that item does not change.

### 2.3 `spec/CP-0001-circlepost-protocol.md`, §2.2

Old:

```markdown
It adds no Delivery Service parsing, cryptographic state, route or MLS capability advertisement.
```

New:

```markdown
It adds no Delivery Service parsing, cryptographic state, route or MLS capability advertisement. [CP-CE-001](profiles/CP-CE-001-content-envelope.md) defines an optional envelope for application data between clients; the Delivery Service takes no part in it.
```

### 2.4 Inventory

The repository then has 15 profiles and 22 documents. These places name or check the old numbers and change with the text: `README.md`, `AGENTS.md`, `tools/publication/README.md`, `tools/publication/edition.json` (new entry `cp-ce-001`, scope `client`), `tools/build-specification.py` and `tools/validate-baseline.py`. `package.json` gets the check of §3, `test-vectors/fixtures/README.md` one paragraph, and `CHANGELOG.md` an entry.

## 3. Test data

A new file `test-vectors/fixtures/content-envelope-cases.json`, SHA-256 `954b52a6183b757cb58d2f4b9912f7c87e806b09d3d5ddda41f90c87f12cf9fa`, has 44 cases. Each has the exact bytes and the result of §6 for a client that supports only `circlepost.text` in version 1.

| Result | Number | Cases |
|---|---|---|
| supported | 4 | text; members in another order; surrounding whitespace; text with quotes, line break and emoji |
| unsupported | 11 | type of an application; empty body of an application; higher version of circlepost.text; unknown circlepost type; empty text; text with a second member; text is a number; 32 levels; largest version; negative integer in body; type of 128 characters |
| not an envelope | 29 | plain text; empty content; demo chat format; other format value; missing version; fifth member; version 0; version as a string; version 1.0; version above the range; body is an array; body is null; type with one label; uppercase letter in type; empty label; hyphen at the end of a label; type of 129 characters; duplicate member; duplicate after unescaping, in body; fraction in body; exponent in body; negative zero; integer beyond the range; 33 levels; byte order mark; invalid UTF-8; unpaired surrogate escape; two values; cut off |

`tools/validate-content-envelope.mjs` reads the file as part of `npm run validate` and gives the expected result for all 44. A second check in Python, written for the proposal and kept outside the repository, agrees. That shows that the rules can be applied together. It is no conformance evidence.

The catalogue keeps its 235 cases, because the profile is optional and no Delivery Service can observe it. Whether optional client profiles get catalogue cases is a separate question.

## 4. Consequences

- **Delivery Services:** none.
- **Clients without the profile:** nothing changes on the wire. The clarification of §2.2 applies to them too.
- **CirclePost-SDK:** can offer functions that write and read the envelope. `send` keeps taking bytes. The demo chats can move to `circlepost.text`; the present demo form has no `format` and is therefore never taken for an envelope.
- **Applications:** define their own types, versions, rights and conflict rules. None of that enters this repository.
- **Privacy:** the envelope is encrypted. It adds roughly 80 to 100 bytes to a record, and the Delivery Service sees only the size.

## 5. Alternatives considered

- **Leave the format to each application.** No change here, but the two gaps of §1 stay, and each application solves them alone.
- **Make the envelope mandatory.** Every application would have to change, and nobody but the application gains from it. The Delivery Service could not check the rule.
- **Put the sender, time or an ID into the envelope.** The log entry already has verified values. A second value could contradict them.
- **Use the IETF draft for message content ([draft-ietf-mimi-content](https://datatracker.ietf.org/doc/draft-ietf-mimi-content/)).** It is an Internet-Draft, uses CBOR and is made for messengers. CirclePost uses JSON everywhere else, and an application can still carry another format as its own bytes.
- **Require canonical JSON (RFC 8785).** MLS already authenticates the exact bytes, so the envelope needs no second canonical form. An application may require one for its `body`.
- **Add files or split content over several messages.** A record holds at most 65536 bytes, and splitting would use up the daily and stored limits of the Circle. Encrypted files need their own proposal with routes and limits.

## 6. Decision of the owner

Accepted 2026-12-30:

1. The text of §2 and the cases of §3.
2. Edition 0.1.0-draft.23 stays, because no byte between a client and a Delivery Service changes and the profile is optional.

## 7. Commits

1. The proposal, without any other change.
2. After acceptance, one commit with the profile, the two edits, the fixture with a check, the inventory, the regenerated checksums and this record set to IN FORCE.

Functions in CirclePost-SDK are separate work outside this repository.
