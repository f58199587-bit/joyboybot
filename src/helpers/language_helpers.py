import os

import yaml

from src.logs import logger


class LanguageLoader:
    _languages = {}
    _languages_present = []
    _loaded = False

    @staticmethod
    def load_yaml(file_path: str) -> dict:
        with open(file_path, encoding="utf8") as file:
            return yaml.safe_load(file)

    @staticmethod
    def load_languages(lang_dir: str = "lang"):
        if LanguageLoader._loaded:
            logger.info("⚠️ Languages already loaded, skipping...")
            return

        logger.info(f"🌍 Loading languages from {lang_dir}/...")

        en_path = os.path.join(lang_dir, "gaul.yml")
        if not os.path.exists(en_path):
            raise FileNotFoundError(f"English language file not found: {en_path}")

        LanguageLoader._languages["gaul"] = LanguageLoader.load_yaml(en_path)
        LanguageLoader._languages_present.append("gaul")

        for filename in os.listdir(lang_dir):
            if not filename.endswith(".yml"):
                continue

            lang_name = filename[:-4]

            if lang_name == "gaul":
                continue

            lang_path = os.path.join(lang_dir, filename)
            LanguageLoader._languages[lang_name] = LanguageLoader.load_yaml(lang_path)

            for key in LanguageLoader._languages["gaul"]:
                if key not in LanguageLoader._languages[lang_name]:
                    LanguageLoader._languages[lang_name][key] = LanguageLoader._languages["gaul"][key]

            LanguageLoader._languages_present.append(lang_name)

        LanguageLoader._loaded = True
        logger.info(
            f"🌍 Loaded {len(LanguageLoader._languages_present)} languages: {', '.join(LanguageLoader._languages_present)}"
        )

    @staticmethod
    def get_string(key: str, lang: str = "gaul") -> str:
        if not LanguageLoader._loaded:
            raise RuntimeError("Languages not loaded! Call load_languages() first")

        try:
            return LanguageLoader._languages[lang][key]
        except KeyError:
            return LanguageLoader._languages["gaul"][key]

    @staticmethod
    def get_all_languages():
        return LanguageLoader._languages_present.copy()
