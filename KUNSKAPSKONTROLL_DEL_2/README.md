## Förutsättningar

Innan du kör projektet behöver du:
1.  **Python** installerat 

## Installation

Följ dessa steg för att sätta upp miljön:

1.  Öppna en terminal och navigera till mappen `KUNSKAPSKONTROLL_DEL_2`.

2.  Skapa en virtuell miljö (rekommenderas):
    ```bash
    python -m venv venv
    ```

3.  Aktivera den virtuella miljön:
    -   **Windows (PowerShell):**
        ```powershell
        .\venv\Scripts\activate
        ```
    -   **Windows (CMD):**
        ```cmd
        .\venv\Scripts\activate.bat
        ```
    -   **Mac/Linux:**
        ```bash
        source venv/bin/activate
        ```

4.  Installera beroenden:
    ```bash
    pip install -r requirements.txt
    ```

## Starta Applikationen

Det enklaste sättet att testa modellen är genom webbgränssnittet (Streamlit).

1.  Se till att din virtuella miljö är aktiverad.
2.  Kör följande kommando:
    ```bash
    streamlit run app.py
    ```
3.  Webbläsaren bör öppnas automatiskt. Om inte, gå till länken som visas i terminalen (oftast `http://localhost:8501`).

I appen kan du ladda upp PDF:er eller bilder av fakturor/kvitton för att se hur AI:n tolkar dem.

## Övriga Skript

Projektet innehåller flera andra användbara skript:

### Generera Data
Om du vill skapa ny syntetisk träningsdata (fakturor):
```bash
python generate_invoices.py
```
Detta skapar bilder i `Dataset/images` och en CSV-fil med etiketter.

### Träna Modellen
För att träna om YOLO-modellen på datan:
```bash
python train.py
```
Detta kommer att träna modellen och spara den bästa versionen som `best.pt`.

### CLI Förutsägelse
För att skapa dataset som för YOLO modellen:
```bash
python create_dataset.py
```
*(Du kan behöva modifiera scriptet för att peka på specifika bildfiler)*.

## Mappstruktur

-   **app.py**: Huvudapplikationen (Streamlit).
-   **train.py**: Skript för att träna AI-modellen.
-   **generate_invoices.py**: Skript för att generera syntetiska fakturor.
-   **best.pt**: Den tränade modellen (vikterna).
-   **poppler/**: Verktyg för att konvertera PDF till bilder (inkluderat i projektet).
-   **processed/**: Mapp där sorterade dokument hamnar.
