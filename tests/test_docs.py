import re
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent

#: README translation files and the language name shown in each navigation bar.
READMES = {
    "README.md": "简体中文",
    "README.zh-TW.md": "繁體中文",
    "README.en.md": "English",
    "README.ja.md": "日本語",
    "README.fr.md": "Français",
    "README.es.md": "Español",
    "README.pt.md": "Português",
    "README.ru.md": "Русский",
    "README.ar.md": "العربية",
}

LINK_RE = re.compile(r"\[([^\]]+)\]\(([^)]+)\)")


class ReadmeTranslationTests(unittest.TestCase):
    def test_all_language_readmes_exist_and_cross_link(self):
        for filename, language in READMES.items():
            path = ROOT / filename
            with self.subTest(file=filename):
                self.assertTrue(path.is_file(), f"missing {filename}")
                text = path.read_text(encoding="utf-8")
                self.assertGreater(len(text), 2000, f"{filename} looks too short")
                for target in READMES:
                    if target == filename:
                        continue  # the current language is shown as plain bold text, not a link
                    self.assertIn(f"]({target})", text, f"{filename} does not link to {target}")
                self.assertIn(language, text, f"{filename} does not mention {language}")

    def test_readme_local_links_exist(self):
        for filename in READMES:
            text = (ROOT / filename).read_text(encoding="utf-8")
            for label, target in LINK_RE.findall(text):
                with self.subTest(file=filename, target=target):
                    if target.startswith(("http://", "https://", "mailto:", "#")):
                        continue
                    link = target.split("#", 1)[0]
                    self.assertTrue(link, f"empty link target in {filename}: {label}")
                    if link.startswith("docs/") or link.startswith("README"):
                        self.assertTrue((ROOT / link).is_file(), f"{filename}: broken link {target}")
                    else:
                        self.assertTrue((ROOT / link).exists(), f"{filename}: broken link {target}")


if __name__ == "__main__":
    unittest.main()