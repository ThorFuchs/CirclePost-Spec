# CP-E16: Unicode noncharacters in the content envelope

**Status:** IN FORCE, 2027-01-02. Owner approval: "Ich nehme das Erratum CP-E16 an." (2027-01-02), in answer to the question whether this proposal is accepted.

**Classification:** clarification with test data. No new rule: [CP-CE-001](../profiles/CP-CE-001-content-envelope.md) §2 already requires JSON under RFC 7493. No route, schema, OpenAPI, status code, limit, signature, record format or conformance case changes. Edition unchanged: **0.1.0-draft.23**.

**Origin:** writing the envelope functions of CirclePost-SDK ([pull request 54](https://github.com/ThorFuchs/CirclePost-SDK/pull/54)).

## 1. Finding

CP-CE-001 §2 says that the bytes MUST be one JSON value under RFC 8259 and RFC 7493, and then lists bounds. [RFC 7493 §2.1](https://www.rfc-editor.org/rfc/rfc7493.html#section-2.1) says that member names and string values MUST NOT include surrogates or noncharacters, whether written directly or as an escape. Noncharacters are 66 code points that Unicode reserves for internal use: U+FDD0 to U+FDEF, and the last two of each of the 17 planes, such as U+FFFE and U+FFFF.

The list in §2 names the surrogates and not the noncharacters. Two things follow:

- `tools/validate-content-envelope.mjs` reads content with a noncharacter as a valid envelope. That contradicts the text.
- None of the 44 cases of CP-E14 has a noncharacter. Two clients can therefore pass all of them and still disagree: one shows a message, and the other reports that it is not an envelope.

## 2. Text

`spec/profiles/CP-CE-001-content-envelope.md`, §2. New item after the first one of the list. Nothing is removed.

```markdown
- no Unicode noncharacter (U+FDD0 to U+FDEF and the last two code points of every plane, such as U+FFFF) in a member name or a string, written directly or as an escape (RFC 7493 §2.1);
```

## 3. Test data

`test-vectors/fixtures/content-envelope-cases.json` gets four cases at its end. The file then has 48 cases and the SHA-256 `fceef97049c656d79dee7a268737fb38ec0ad6bd880845fccbcdc88929d1e14e`.

| Case | Content | Result |
|---|---|---|
| `text-with-replacement-character` | U+FFFD in the text, a neighbour that is allowed | supported |
| `noncharacter-in-text` | U+FFFF in the text, written directly | not an envelope |
| `escaped-noncharacter-in-body` | U+1FFFE in the body, as the escape `\ud83f\udffe` | not an envelope |
| `noncharacter-in-a-member-name` | U+FDD0 as a member name in the body | not an envelope |

```json
    {"id": "text-with-replacement-character", "contentHex": "7b22666f726d6174223a22636972636c65706f73742d636f6e74656e742f31222c2274797065223a22636972636c65706f73742e74657874222c2276657273696f6e223a312c22626f6479223a7b2274657874223a22efbfbd227d7d", "result": "supported"},
    {"id": "noncharacter-in-text", "contentHex": "7b22666f726d6174223a22636972636c65706f73742d636f6e74656e742f31222c2274797065223a22636972636c65706f73742e74657874222c2276657273696f6e223a312c22626f6479223a7b2274657874223a22efbfbf227d7d", "result": "not-an-envelope"},
    {"id": "escaped-noncharacter-in-body", "contentHex": "7b22666f726d6174223a22636972636c65706f73742d636f6e74656e742f31222c2274797065223a226f72672e6578616d706c652e6e6f7465732e656e747279222c2276657273696f6e223a312c22626f6479223a7b2261223a225c75643833665c7564666665227d7d", "result": "not-an-envelope"},
    {"id": "noncharacter-in-a-member-name", "contentHex": "7b22666f726d6174223a22636972636c65706f73742d636f6e74656e742f31222c2274797065223a226f72672e6578616d706c652e6e6f7465732e656e747279222c2276657273696f6e223a312c22626f6479223a7b22efb790223a317d7d", "result": "not-an-envelope"}
```

`tools/validate-content-envelope.mjs` changes with it:

```diff
-  const v=JSON.parse(t);return v.isWellFormed()?v:fail("unpaired surrogate");
+  const v=JSON.parse(t);if(!v.isWellFormed())fail("unpaired surrogate");
+  return /\p{Noncharacter_Code_Point}/u.test(v)?fail("noncharacter"):v;
-if(cases.length!==44||new Set(cases.map(c=>c.id)).size!==44||wrong.length){
+if(cases.length!==48||new Set(cases.map(c=>c.id)).size!==48||wrong.length){
-}else console.log("PASS content envelope: 44 cases read as CP-CE-001 requires.");
+}else console.log("PASS content envelope: 48 cases read as CP-CE-001 requires.");
```

The check before this erratum gives the wrong result for the last three cases, and the changed one gives the expected result for all 48. The reader in pull request 54 of CirclePost-SDK, written before these cases, gives the expected result for the four. This is no conformance evidence.

## 4. Consequences

- **Delivery Services:** none. They never see the envelope.
- **Clients with the profile:** a client that accepts noncharacters today has to refuse them, when it writes and when it reads. A person can hardly type one, but pasted text can contain one. An application then says before sending that the text is not allowed, or removes the character.
- **CirclePost-SDK:** the functions of pull request 54 already do this. Only its copy of the cases is renewed.
- **Not covered:** CP-0001 Appendix G also refers to RFC 7493 for the JSON between a client and a Delivery Service, and does not name noncharacters either. This erratum does not touch it.

## 5. Alternative considered

**Allow noncharacters.** The text would then have to make an exception from RFC 7493. Some JSON libraries refuse such strings or replace the character, so the same message could still read differently in two applications.

## 6. Decision of the owner

Accepted 2027-01-02:

1. The text of §2 and the cases of §3.
2. Edition 0.1.0-draft.23 stays, because no byte between a client and a Delivery Service changes and the rule is already in the text by reference.

## 7. Commits

1. The proposal, without any other change.
2. After acceptance, one commit with the profile, the cases, the check, the regenerated checksums, the name of this erratum in `test-vectors/fixtures/README.md`, an entry in `CHANGELOG.md` and this record set to IN FORCE.
