"""Build i18n/<lang>.po of any add-on of the app from the JSON parts, checking each translation.

Usage: python3 build_po.py <pot file> <module i18n dir> <lang> [<lang> ...]
(parts in work/<lang>_partN.json, index → translation; strings.json maps every index to its English source, so a
string shared by several add-ons is translated once: parts 1-5 the core, 6 the Phase 5 add-ons and new core
strings, 7 the standards add-ons, 8 the Phase 5 widgets)
A translation is dropped (left empty, so Odoo shows English) when its placeholders or tags differ from the source.
"""
import glob
import json
import os
import re
import sys

import polib

HERE = os.path.dirname(os.path.abspath(__file__))
PLACEHOLDER = re.compile(r"%\(\w+\)[-+#0]*\d*(?:\.\d+)?[sdfr]|%[-+#0]*\d*(?:\.\d+)?[sdfr%]|\{\{.*?\}\}|\$\{[^}]*\}|\{\w*\}")
TAG = re.compile(r"</?[a-zA-Z][^>]*>")
HEADERS = {"de": "German", "fr": "French", "es": "Spanish", "ar": "Arabic"}


def check(source, target):
    if sorted(PLACEHOLDER.findall(source)) != sorted(PLACEHOLDER.findall(target)):
        return "placeholders"
    if sorted(TAG.findall(source)) != sorted(TAG.findall(target)):
        return "tags"
    return None


def keep_edges(source, target):
    """Same leading and trailing whitespace as the source."""
    lead = source[:len(source) - len(source.lstrip())]
    trail = source[len(source.rstrip()):]
    return lead + target.strip() + trail


def main(pot_path, i18n_dir, langs):
    pot = polib.pofile(pot_path)
    strings = json.load(open(os.path.join(HERE, "strings.json")))
    index_of = {msgid: key for key, msgid in strings.items()}
    for lang in langs:
        translations = {}
        for part in sorted(glob.glob(os.path.join(HERE, "work", f"{lang}_part*.json"))):
            translations.update(json.load(open(part)))
        po = polib.POFile(wrapwidth=78)
        po.metadata = {
            "Project-Id-Version": "Odoo Server 20.0",
            "Report-Msgid-Bugs-To": "",
            "Last-Translator": "TechKhedut Inc.",
            "Language-Team": HEADERS.get(lang, lang),
            "Language": lang,
            "MIME-Version": "1.0",
            "Content-Type": "text/plain; charset=UTF-8",
            "Content-Transfer-Encoding": "",
            "Plural-Forms": "",
        }
        done, rejected, missing = 0, [], 0
        for entry in pot:
            if not entry.msgid:
                continue
            target = translations.get(index_of.get(entry.msgid, ""), "")
            if target:
                target = keep_edges(entry.msgid, target)
                problem = check(entry.msgid, target)
                if problem:
                    rejected.append((index_of[entry.msgid], problem))
                    target = ""
            else:
                missing += 1
            po.append(polib.POEntry(msgid=entry.msgid, msgstr=target, occurrences=entry.occurrences,
                                    comment=entry.comment, tcomment=entry.tcomment, flags=list(entry.flags),
                                    msgctxt=entry.msgctxt))
            done += bool(target)
        po.save(os.path.join(i18n_dir, f"{lang}.po"))
        print(f"{lang}: {done} translated, {missing} missing, {len(rejected)} rejected {rejected[:15]}")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2], sys.argv[3:])
