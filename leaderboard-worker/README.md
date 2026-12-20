# VOID SURVIVORS – tabulka hráčů (CrazyGames)

Malý server pro tabulku hráčů ve webové verzi hry na CrazyGames. Běží zdarma na Cloudflare
(Worker + databáze D1). Hra posílá token hráče CrazyGames, server ho ověří veřejným klíčem
CrazyGames – do tabulky se tak dostanou jen přihlášení hráči a cizí jméno nejde podvrhnout.

## Založení (jednou)

[![Deploy to Cloudflare](https://deploy.workers.cloudflare.com/button)](https://deploy.workers.cloudflare.com/?url=https://github.com/Fergus0nn/voidsurvivors-media/tree/main/leaderboard-worker)

1. Klikni na tlačítko výše.
2. Přihlas se do Cloudflare (nebo si zdarma založ účet) a propoj GitHub.
3. Nech výchozí názvy (`void-survivors-leaderboard`) a klikni na **Create and deploy**.
4. Po nasazení zkopíruj adresu serveru (končí na `.workers.dev`) – ta se vloží do hry
   (`window.VS` → `LB_URL` v `index.html` webového buildu).

Databázová tabulka se vytvoří sama při prvním dotazu.

**Nasazeno 20. 12. 2026:** `https://void-survivors-leaderboard.karlovsky-daniel4.workers.dev`
(Cloudflare účet Daniela, databáze D1 `void-survivors-leaderboard`). Nasazený kód je v soukromé kopii
`Fergus0nn/void-survivors-leaderboard` – každý push do její větve `main` se sám nasadí. Změny serveru
proto dělat tam (a sem je pro přehled zkopírovat).

## Co server umí

- `GET /` – kontrola, že běží
- `GET /top?limit=100&period=d` – nejlepší hráči: nejdelší čas, nejvíc zabití, nejvyšší úroveň (+ moje pořadí, když přijde token).
  Období `period`: `d` = dnešek, `w` = tento týden (od pondělí), `m` = tento měsíc, `all` = celkově (výchozí).
  Počítá se ve světovém čase UTC, staré dny/týdny/měsíce server sám občas smaže.
- `POST /submit` – uložení nejlepších výsledků (hlavička `Authorization: Bearer <token CrazyGames>`)

Volitelně jde v nastavení Workeru přidat proměnnou `GAME_ID` (ID hry na CrazyGames) – pak server
přijme jen tokeny z této hry.
