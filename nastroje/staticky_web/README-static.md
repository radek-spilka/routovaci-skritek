# ⚠️ Routovací Skřítek – statická ukázka

Statická verze webu fiktivní firmy Routovací Skřítek s. r. o. (jen HTML, CSS, JavaScript a JSON, bez serveru). Slouží jako ukázka, jak web vypadá – přihlášení, košík ani administrace tu nejsou.

🌐 **Web:** [www.routovaciskritek.cz](https://www.routovaciskritek.cz)

**Celá aplikace (FastAPI, SQLite, role, objednávky, sklad):** [radek-spilka/routovaci-skritek](https://github.com/radek-spilka/routovaci-skritek)

## ⚙️ Jak vzniká
Celý web je ve složce `docs/`, odkud ho publikuje GitHub Pages. Soubory v ní se **neupravují ručně**, vytváří je skript `nastroje/staticky_web/generuj.py` z hlavního projektu:

```bash
python nastroje/staticky_web/generuj.py ..\routovaci-skritek-static-web
```

Filtrování katalogu běží v prohlížeči nad souborem `docs/data/produkty.json`.

## 👥 Autor
[@radek-spilka](https://github.com/radek-spilka)
