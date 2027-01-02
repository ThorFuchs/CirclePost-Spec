# CP-CE-001 — Content envelope

**Status:** Normative profile, optional for clients, frozen with this edition; it changes only through numbered errata. Independent review open. Not a qualification.  
**Version:** 1.0-draft.1  
**Date:** 2026-12-30

## 1. Scope

This optional client profile defines a small JSON object around the content of an application message. It tells the receiving application what kind of content it holds. The envelope is MLS application data and exists only inside the encryption. It changes no Append, record, signature, authenticated_data or limit.

The Delivery Service takes no part. It MUST NOT parse, require, advertise or report the envelope, and no capability or feature name exists for it. A client that does not implement this profile stays conforming, and its application data stays opaque bytes of its own choice.

The meaning of an application's content, and who may change it, is outside CirclePost.

## 2. Format

One application message holds exactly one envelope and nothing else. The envelope is a JSON object with exactly these four members, in any order:

| Member | Value |
|---|---|
| `format` | the string `circlepost-content/1` |
| `type` | the kind of content, a name under §3 |
| `version` | the version of this kind, an integer 1..9007199254740991 |
| `body` | a JSON object; its members are defined by `type` and `version` |

The bytes MUST be one JSON value under RFC 8259 and RFC 7493 with these bounds:

- UTF-8 without a byte order mark, without invalid UTF-8 and without unpaired surrogate escapes;
- no Unicode noncharacter (U+FDD0 to U+FDEF and the last two code points of every plane, such as U+FFFF) in a member name or a string, written directly or as an escape (RFC 7493 §2.1);
- no duplicate member names in any object, compared after unescaping;
- every number is a canonical integer in -9007199254740991..9007199254740991, without fraction, exponent or negative zero; an application writes other numbers as strings;
- at most 32 nested levels of objects and arrays, the envelope object being the first;
- no bytes after the value other than JSON whitespace.

A sender SHOULD write no unneeded whitespace. The protected record keeps the size limit of CP-MLS-001 §3. This profile defines no splitting of content over several messages. An application that finds its content too large MUST NOT send it and SHOULD say so before it prepares a record.

Binary data in `body` is a string in unpadded base64url. It suits small values. This profile defines no transfer of files.

## 3. Names of types

A `type` has 3 to 128 characters and at least two labels separated by dots. A label has lowercase ASCII letters, digits and single inner hyphens; the first character of the name is a letter.

An application uses the reversed form of a domain name under its control, followed by at least one label of its own, for example `org.example.notes.entry`. There is no registry. Names that begin with `circlepost.` are reserved for this specification.

A change that a receiver of the present version would misread needs a new `version` or a new `type`.

## 4. The type circlepost.text

`circlepost.text` in version 1 is plain text for people to read. Its `body` has exactly one member, `text`, a nonempty string. A client that implements this profile SHOULD support it.

## 5. What the envelope leaves out

The sender, the Circle, the MessageID, the sequence and the time of storage come only from the verified log entry under CP-MLS-001 §§3 and 5 and CP-0001 §6.2. A sender MUST NOT add them as members of the envelope. If `body` holds similar values, such as the time an entry was written, they are statements of the sender and MUST NOT replace the verified ones.

A MessageID is no lasting identity of content, because a new attempt after proven nonacceptance uses a fresh one. An application that needs such an identity puts its own into `body`.

## 6. Receiving

A client reads an envelope only after the complete MLS verification of CP-MLS-001 §5. The result is one of three:

- *supported*: the envelope is valid, and the application supports its `type` and `version`;
- *unsupported*: the envelope is valid, but the application does not support its `type` or `version`, or `body` breaks the rules of that type;
- *not an envelope*: the bytes break §2 or §3.

In the last two cases the client MUST NOT guess the meaning or present the content as text. It MUST record an explicit disposition and continue with the next log entry: the content neither blocks the cursor nor stops later sends. It SHOULD tell the person that a message could not be shown, and SHOULD keep the exact bytes of unsupported content, so that a later version of the application can read them. An application MAY treat bytes that are not an envelope under an earlier format of its own.

This profile defines no automatic answer to a message. CP-DR-001 is unchanged.

## 7. Security

A valid envelope proves nothing about permission. MLS authenticates the Member that sent it; whether that Member may do what `body` asks is a decision of the application. Received content is untrusted input: a client applies the bounds of §2 before it builds larger structures from it.

`type` and `version` are encrypted with the content. The size of the record stays visible to the Delivery Service; padding remains a local choice under CP-MLS-001 §3.
