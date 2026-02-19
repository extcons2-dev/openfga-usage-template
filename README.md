# OpenFGA – Python Test Scripts + FastAPI Template

Questa repo è pensata per:
1) **testare** rapidamente un’istanza OpenFGA (HTTP API)
2) **caricare** un modello di esempio + tuple di esempio
3) **verificare** relazioni (Check, Read, List Objects)
4) mostrare un **template FastAPI** su come usare OpenFGA dentro endpoint applicativi

> Nota: in questa conversazione non ho accesso al vostro Google Drive (quindi non posso leggere la vostra guida/README “00”).
> Se mi carichi quel file qui in chat, adatto immediatamente nomi variabili, URL, auth flow e qualsiasi dettaglio specifico del vostro setup.

---

## 1) Requisiti

- Python 3.10+
- Accesso ad una istanza OpenFGA raggiungibile via HTTP (es. `http://localhost:8080`)

OpenFGA espone tipicamente:
- HTTP API: porta `8080`
- Playground (solo dev): porta `3000`

---

## 2) Setup rapido

```bash
python -m venv .venv
source .venv/bin/activate   # Linux/Mac
# .venv\Scripts\activate  # Windows PowerShell

pip install -r requirements.txt
cp .env.example .env
```

Poi apri `.env` e inserisci i valori.

---

## 3) Variabili ambiente

Il codice legge sia `OPENFGA_*` che `FGA_*` (fallback), per compatibilità con la documentazione ufficiale.

- `OPENFGA_API_URL` (o `FGA_API_URL`) – es. `http://127.0.0.1:8080`
- `OPENFGA_API_TOKEN` (o `FGA_API_TOKEN`) – opzionale (se il server richiede bearer token)
- `OPENFGA_STORE_ID` (o `FGA_STORE_ID`) – opzionale: se non lo metti lo script crea uno store nuovo
- `OPENFGA_MODEL_ID` (o `FGA_MODEL_ID`) – opzionale: se non lo metti lo script scrive un modello demo e usa l’id generato

Altre opzioni utili:
- `OPENFGA_TIMEOUT_SECONDS` (default 10)
- `OPENFGA_VERIFY_TLS` (default true) – metti `false` per ambienti self-signed
- `OPENFGA_CA_BUNDLE` – path CA bundle se serve

---

## 4) Eseguire lo “smoke test” completo

Questo comando:
- crea uno Store se non c’è `STORE_ID`
- scrive il modello demo se non c’è `MODEL_ID`
- carica tuple di esempio (gruppi, documenti, ruoli)
- esegue varie `check`
- esegue `list-objects` per verificare accessi

```bash
python scripts/00_smoke_all.py
```

Alla fine stampa un riepilogo e (se ha creato store/model) ti stampa anche gli ID da copiare in `.env`.

---

## 5) Eseguire i singoli step

Puoi eseguire step-by-step:

```bash
python scripts/01_create_store.py
python scripts/02_write_model.py
python scripts/03_load_sample_tuples.py
python scripts/04_check_relations.py
python scripts/05_read_tuples.py
python scripts/06_list_objects.py
```

---

## 6) Avviare FastAPI (template)

```bash
uvicorn app.main:app --reload --port 8000
```

### Endpoint inclusi (esempi)

- `POST /documents/{doc_id}/share` – assegna una relazione (viewer/editor/owner) ad un user o gruppo
- `POST /groups/{group_id}/members/{user_id}` – aggiunge un membro ad un gruppo
- `GET /documents/{doc_id}/check` – verifica se un utente ha una relazione (default: `can_view`)
- `GET /users/{user_id}/documents` – lista documenti che l’utente può vedere (ListObjects)
- `GET /tuples` – read tuples (debug)

Vedi esempi `curl` in fondo al file `app/main.py`.

---

## 7) Modello demo (testuale) + concetti chiave

Il modello demo esprime:

- `group#member` (membri del gruppo)
- `document` con relazioni dirette `owner`, `editor`, `viewer`
- relazioni derivate:
  - `can_view = viewer OR editor OR owner`
  - `can_edit = editor OR owner`

### 7.1) Modello in formato testuale (FGA DSL)

> Il file “sorgente” usato dagli script è `data/model_demo.json` (OpenFGA API richiede il JSON per `write_authorization_model`).
> Qui sotto lo stesso modello è mostrato in **formato testuale** per leggibilità.

```fga
model
  schema 1.1

type user

type group
  relations
    define member: [user]

type document
  relations
    # relazioni dirette
    define owner: [user]

    # editor è unione: direttamente user oppure chi è owner
    define editor: [user] or owner

    # viewer è unione: direttamente user o userset group#member oppure chi è editor
    define viewer: [user, group#member] or editor

    # relazioni derivate (non sono tuple persistite)
    define can_view: viewer or editor or owner
    define can_edit: editor or owner
```

### 7.2) Formato tuple e “userset” (esempi)

Una tuple ha forma:

- `user`: soggetto (es. `user:alice` oppure un **userset** come `group:engineering#member`)
- `relation`: es. `viewer`, `editor`, `owner`
- `object`: es. `document:doc1`

Esempi tipici (coerenti con `data/tuples_demo.json`):

- membership:
  - `user:alice  member  group:engineering`
  - `user:bob    member  group:engineering`
- permessi documenti:
  - `user:alice                 owner   document:doc1`
  - `user:carol                 editor  document:doc1`
  - `group:engineering#member   viewer  document:doc1`

> Nota: il “userset” `group:engineering#member` significa “tutti i membri del gruppo engineering”.

---

## 8) Note operative importanti

- I **modelli** OpenFGA sono **immutabili**: ogni scrittura crea una nuova versione (nuovo `authorization_model_id`).
  In produzione è buona pratica “pinnare” `STORE_ID` e `MODEL_ID` in config.  
- Le `read` restituiscono **solo relazioni dirette**; per relazioni derivate usa `check` o `list-objects`.

---

## 9) Troubleshooting

- 401/403: token mancante/errato (se il server richiede auth)
- 404 store not found: `STORE_ID` errato o store cancellato
- 400 invalid tuple/model: controlla formati `user`, `object` e `schema_version`

Per debug HTTP dettagliato, esporta:

```bash
export OPENFGA_DEBUG_HTTP=true
```

e riesegui lo script.

---

## FastAPI – endpoint inclusi (dettaglio)

### Permessi documenti

- **GRANT**: `POST /documents/{doc_id}/share`
  - Scrive una tuple diretta (user, relation, object)
  - Body: `{ "user": "user:alice", "relation": "viewer" }`

- **REVOKE**: `DELETE /documents/{doc_id}/share`
  - Cancella una tuple diretta
  - Body: `{ "user": "user:alice", "relation": "viewer" }`

- **UPDATE/REPLACE (role)**: `PUT /documents/{doc_id}/set-role`
  - Implementa un “aggiornamento” in modo idempotente:
    1) delete tutte le tuple dirette tra {viewer, editor, owner} per quel subject+document
    2) write della nuova role (viewer/editor/owner)
  - Body: `{ "user": "user:alice", "role": "editor" }`

- **REVOKE-ALL (direct)**: `DELETE /documents/{doc_id}/revoke-all`
  - Rimuove un set di relazioni dirette per un subject su un document (default viewer/editor/owner)
  - Body: `{ "user": "user:alice", "relations": ["viewer","editor","owner"] }`

> Importante: le relazioni derivate (es. `can_view`) non sono tuple salvate e non si cancellano direttamente.
> Se un utente mantiene accesso tramite un gruppo, la revoca di una tuple diretta può non cambiare l’esito di `check(can_view)`.

### Membership gruppi

- `POST /groups/{group_id}/members/{user_id}` aggiunge membro
- `DELETE /groups/{group_id}/members/{user_id}` rimuove membro

### Query

- `GET /documents/{doc_id}/check?user_id=alice&relation=can_view` → Check
- `GET /users/{user_id}/documents?relation=can_view` → ListObjects
- `GET /tuples?object=document:doc1` → Read tuples (debug)

---

## Script aggiuntivi

Oltre agli script base, ci sono esempi per:

- `scripts/07_revoke_example.py` – revoca tuple e verifica comportamento
- `scripts/08_update_example.py` – “update” (delete+write) di una role-style relation
