# Definition (single-language) dictionaries

NDS supports a second kind of dictionary besides the usual bilingual ones: a
*definition* dictionary, which is monolingual (e.g. `dict-sme`, North Sámi
words explained in North Sámi). It is set up in the `Dictionaries` section of
a project config with `type: definition`, with `source` and `target` set to
the same language.

## Activating it: copy the settings to the live config

**The settings for the definition dictionary are only present as comments in
the config template, `neahtta/neahtta/configs/sanit.config.yaml.in`. They must
be copied, uncommented, into the live config file,
`neahtta/neahtta/configs/sanit.config.yaml`, for the dictionary to be
active.** (The live config files are not tracked by git.)

Look for the commented-out block starting with
`# sme definition (monolingual) dictionary` at the end of the `Dictionaries`
section of `sanit.config.yaml.in`. In the live config it should look like:

```yaml
  - source: sme
    target: sme
    type: definition
    dict_source: "repo:dict-sme"
    path: 'dicts/sme-sme.xml'
    autocomplete: false
    # dict-sme has no `context` on <l>, which selects paradigms (impersonal
    # verbs, ...) and the pronoun hints in paradigms, so take it from sme-nob
    borrow_lemma_attributes:
      from: [sme, nob]
      attributes: [context]
```

Then compile the dictionary (this builds `neahtta/neahtta/dicts/sme-sme.xml`
from the `dict-sme` repository) and restart the app:

    nds compile sanit

`borrow_lemma_attributes` needs the `sme -> nob` dictionary to be in the same
config.

## Config fields

- `type`: `translation` (the default, bilingual) or `definition`.
- `borrow_lemma_attributes` (definition dictionaries only): attributes of
  `<l>` to copy from another dictionary in the config (`from: [source,
  target]`), for words with the same lemma and pos. Values the definition
  dictionary already has are kept, and if the other dictionary has
  conflicting values for a word, nothing is copied for it.

## How it behaves

- Entries without any content (no definition, example, synonym/antonym or
  idiom) are hidden: searching for them gives "not found".
- `pos` is on `<lg>` in the sources; it is copied onto each `<l>` when the
  dictionary is loaded, so paradigm templates and rules work unchanged.
- Entries are rendered with `definition_dict_entry.template` and
  `definition_dict_detail_entry.template` (with the macros in
  `definition_dict.macros`), in place of `entry.template` and
  `detail_entry.template`.
- `<d_ref>` (in definitions, synonyms and antonyms) become links to the
  referred entry, or plain text if that entry is hidden.
- The dictionary is listed as e.g. "Davvisámegiella (definitions)", without
  a swap button.
- Tags in paradigms use the Norwegian labels of `sme -> nob` (see
  `user_friendly_tags/sme_to_nob.relabel`), as there are no North Sámi labels
  yet.

## Known gaps

- New UI strings need translations: "%(language)s (definitions)",
  "Synonyms", "Antonyms", "Idioms and fixed expressions".
- `nds compile` doesn't validate definition dictionaries (they have a RelaxNG
  schema, not a DTD).
