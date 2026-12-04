"""Tests for definition (monolingual) dictionaries, such as dict-sme.

These don't need a running app or any FSTs: they test XML lookup and
the entry formatters directly, on a small inline dictionary.
"""

from lxml import etree

from neahtta.config import DictionaryEntry
from neahtta.nds_lexicon.formatters import EntryNodeIterator, SimpleJSON
from neahtta.nds_lexicon.lexicon import (
    DICT_TYPE_DEFINITION,
    XMLDict,
    default_xpaths_for_type,
)

DEFINITION_XML = """<r>
   <e batch="2604">
      <lg pos="N">
         <l>arkiiva</l>
      </lg>
      <dg id="a">
         <d>čoakkáldat mas sáhttet leat <d_ref lemma="dokumeanta" pos="N">dokumeanttat</d_ref>, dávvirat jna.</d>
         <d/>
         <syng>
            <d_ref lemma="vuorká" pos="N" dg_id="b">vuorká</d_ref>
         </syng>
         <xg>
            <x>Buot áššebáhpárat galget arkiivii biddjojuvvot.</x>
            <x>  Min digitála   arkiivvas  </x>
         </xg>
      </dg>
      <dg id="b">
         <d/>
      </dg>
      <dg id="c">
         <d/>
         <xg><x>Dát lea arkiiva.</x></xg>
      </dg>
      <ig>
         <i>arkiivii bidjat</i>
         <idg>
            <id>vurket</id>
            <ix>Son bijai dan arkiivii.</ix>
         </idg>
      </ig>
   </e>
   <e>
      <lg pos="N">
         <l type="G3">gássa</l>
      </lg>
   </e>
   <e>
      <lg pos="V">
         <l>arkiiva</l>
      </lg>
   </e>
</r>
"""

TRANSLATION_XML = """<r>
   <e>
      <lg><l pos="N">arkiiva</l></lg>
      <mg><tg xml:lang="nob"><t pos="N">arkiv</t></tg></mg>
      <ig><i>arkiivii bidjat</i><it>arkivere</it></ig>
   </e>
</r>
"""


def definition_dict():
    tree = etree.ElementTree(etree.fromstring(DEFINITION_XML))
    return XMLDict(tree=tree, options=default_xpaths_for_type(DICT_TYPE_DEFINITION))


def test_dictionary_entry_type():
    base = {"source": "sme", "target": "sme", "path": "dicts/sme-sme.xml"}
    assert not DictionaryEntry(base).is_definition
    assert DictionaryEntry({**base, "type": "definition"}).is_definition
    entry = DictionaryEntry(
        {**base, "type": "definition", "dict_source": "repo:dict-sme"}
    )
    assert entry.repo == "dict-sme"


def test_lookup_lemma_pos_on_lg():
    d = definition_dict()
    assert len(d.lookupLemma("arkiiva")) == 2
    nouns = d.lookupLemmaPOS("arkiiva", "N")
    assert len(nouns) == 1
    assert nouns[0].find("dg") is not None
    assert len(d.lookupLemmaPOSAndType("gássa", "N", "G3")) == 1
    assert len(d.lookupOtherLemmaAttr(pos="V")) == 1


def test_definition_groups():
    entry = definition_dict().lookupLemmaPOS("arkiiva", "N")[0]
    it = EntryNodeIterator([entry])

    lemma, pos, _, _, _ = it.l_node(entry)
    assert (lemma, pos) == ("arkiiva", "N")

    groups = it.definition_groups(entry)
    # dg "b" only has an empty <d/>, so it is dropped. dg "c" has an empty
    # <d/>, but examples, so it is kept (unfinished definitions in dict-sme)
    assert [g["id"] for g in groups] == ["a", "c"]
    assert groups[1]["definitions"] == []
    assert groups[1]["examples"] == ["Dát lea arkiiva."]
    dg = groups[0]
    # the empty <d/> is dropped, and d_ref text is part of the definition
    assert [d["text"] for d in dg["definitions"]] == [
        "čoakkáldat mas sáhttet leat dokumeanttat, dávvirat jna."
    ]
    assert dg["definitions"][0]["refs"][0]["lemma"] == "dokumeanta"
    assert dg["synonyms"][0]["lemma"] == "vuorká"
    assert dg["synonyms"][0]["dg_id"] == "b"
    assert dg["antonyms"] == []
    assert dg["examples"] == [
        "Buot áššebáhpárat galget arkiivii biddjojuvvot.",
        "Min digitála arkiivvas",
    ]

    assert it.idioms(entry) == [
        {
            "idiom": "arkiivii bidjat",
            "definitions": [
                {"text": "vurket", "examples": ["Son bijai dan arkiivii."]}
            ],
        }
    ]


def test_lemma_only_entry():
    entry = definition_dict().lookupLemmaPOSAndType("gássa", "N", "G3")[0]
    it = EntryNodeIterator([entry])
    assert it.definition_groups(entry) == []
    assert it.idioms(entry) == []


def test_simple_json_falls_back_to_definitions():
    entry = definition_dict().lookupLemmaPOS("arkiiva", "N")[0]
    (result,) = list(SimpleJSON([entry], source_lang="sme", target_lang="sme"))
    assert result["pos"] == "N"
    assert result["right"] == [
        "čoakkáldat mas sáhttet leat dokumeanttat, dávvirat jna."
    ]
    assert result["definitions"][0]["id"] == "a"


def test_translation_dict_unaffected():
    tree = etree.ElementTree(etree.fromstring(TRANSLATION_XML))
    d = XMLDict(tree=tree)
    (entry,) = d.lookupLemmaPOS("arkiiva", "N")
    it = EntryNodeIterator([entry])
    assert it.l_node(entry)[1] == "N"
    assert it.definition_groups(entry) == []
    # bilingual <ig><i/><it/></ig> idioms are left to the templates
    assert it.idioms(entry) == []


def test_definition_xml_dict_hides_entries_without_content():
    from neahtta.nds_lexicon.lexicon import DefinitionXMLDict

    xml = """<r>
       <e><lg pos="N"><l>defined</l></lg><dg id="a"><d>a definition</d></dg></e>
       <e><lg pos="N"><l>lemmaonly</l></lg></e>
       <e><lg pos="N"><l>examplesonly</l></lg><dg><d/><xg><x>example</x></xg></dg></e>
       <e><lg pos="A"><l>idiomonly</l></lg><ig><i>idiom</i><idg><id>meaning</id></idg></ig></e>
       <e><lg pos="V"><l>synonymonly</l></lg><dg><d/><syng><d_ref lemma="x" pos="V">x</d_ref></syng></dg></e>
       <e><lg pos="V"><l>emptydg</l></lg><dg><d/></dg></e>
    </r>"""
    tree = etree.ElementTree(etree.fromstring(xml))
    d = DefinitionXMLDict(
        tree=tree, options=default_xpaths_for_type(DICT_TYPE_DEFINITION)
    )
    assert [e.findtext("lg/l") for e in tree.getroot()] == [
        "defined",
        "examplesonly",
        "idiomonly",
        "synonymonly",
    ]
    assert d.lookupLemma("lemmaonly") == []
    assert d.has_entry("defined", "N")
    assert not d.has_entry("defined", "V")
    assert d.has_entry("idiomonly")
    assert d.has_entry("examplesonly")
    assert not d.has_entry("emptydg")


def test_definition_segments():
    d = etree.fromstring(
        '<d>alla jietna, geahča <d_ref lemma="allat" pos="A">allat</d_ref>, '
        '<d_ref lemma="jietna" pos="N" dg_id="b">jiena</d_ref></d>'
    )
    segments = EntryNodeIterator._segments(d)
    assert [s.get("text") or s["ref"]["lemma"] for s in segments] == [
        "alla jietna, geahča ",
        "allat",
        ", ",
        "jietna",
    ]
    assert segments[3]["ref"]["text"] == "jiena"
    assert segments[3]["ref"]["dg_id"] == "b"


def test_definition_xml_dict_copies_pos_to_l():
    """The rest of NDS (paradigm templates and rules, ...) reads lg/l/@pos"""
    from neahtta.nds_lexicon.lexicon import DefinitionXMLDict

    xml = """<r>
       <e><lg pos="N"><l>báhkka</l><l hid="2">páhkka</l></lg><dg><d>a</d></dg></e>
       <e><lg pos="V"><l pos="N">odd</l></lg><dg><d>b</d></dg></e>
    </r>"""
    tree = etree.ElementTree(etree.fromstring(xml))
    DefinitionXMLDict(tree=tree, options=default_xpaths_for_type(DICT_TYPE_DEFINITION))
    assert tree.xpath("e/lg/l/@pos") == ["N", "N", "N"]


def test_lookup_finds_every_spelling_variant():
    """re:test(lg/l/text(), ...) only tested the first <l> of an entry"""
    xml = """<r>
       <e><lg pos="V"><l>firtet</l><l>virtet</l></lg><dg><d>a</d></dg></e>
       <e><lg pos="N"><l>gássa</l><l type="G3">gássá</l></lg><dg><d>b</d></dg></e>
    </r>"""
    tree = etree.ElementTree(etree.fromstring(xml))
    d = XMLDict(tree=tree, options=default_xpaths_for_type(DICT_TYPE_DEFINITION))
    assert len(d.lookupLemma("virtet")) == 1
    assert len(d.lookupLemmaPOS("virtet", "V")) == 1
    # type must be on the <l> that matched
    assert len(d.lookupLemmaPOSAndType("gássá", "N", "G3")) == 1
    assert len(d.lookupLemmaPOSAndType("gássa", "N", "G3")) == 0


def test_borrow_lemma_attributes():
    from neahtta.nds_lexicon.lexicon import DefinitionXMLDict

    source = etree.ElementTree(
        etree.fromstring(
            """<r>
       <e><lg><l pos="V" context="mun">juhkat</l></lg></e>
       <e><lg><l pos="V" context="upers">virtet</l></lg></e>
       <e><lg><l pos="Num" context="gápmagat">miljovdna</l></lg></e>
       <e><lg><l pos="Num">miljovdna</l></lg></e>
       <e><lg><l pos="V" context="mun">ollet</l></lg></e>
    </r>"""
        )
    )
    defs = etree.ElementTree(
        etree.fromstring(
            """<r>
       <e><lg pos="V"><l>juhkat</l></lg><dg><d>a</d></dg></e>
       <e><lg pos="V"><l>firtet</l><l>virtet</l></lg><dg><d>b</d></dg></e>
       <e><lg pos="Num"><l>miljovdna</l></lg><dg><d>c</d></dg></e>
       <e><lg pos="N"><l>juhkat</l></lg><dg><d>d</d></dg></e>
       <e><lg pos="V"><l context="sii">ollet</l></lg><dg><d>e</d></dg></e>
    </r>"""
        )
    )
    opts = default_xpaths_for_type(DICT_TYPE_DEFINITION)
    d = DefinitionXMLDict(tree=defs, options=opts)
    copied = d.borrow_lemma_attributes(XMLDict(tree=source), ["context"])

    context = {
        (l.text, l.get("pos")): l.get("context") for l in defs.iterfind("e/lg/l")
    }
    assert context[("juhkat", "V")] == "mun"
    # borrowed via the second spelling, set on both
    assert context[("firtet", "V")] == "upers"
    assert context[("virtet", "V")] == "upers"
    # homographs with different values in the source: not copied
    assert context[("miljovdna", "Num")] is None
    # pos must match
    assert context[("juhkat", "N")] is None
    # existing values are kept
    assert context[("ollet", "V")] == "sii"
    assert copied == {"context": 2}
