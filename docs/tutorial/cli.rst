Kommandozeile
=============

Während die :doc:`interaktive Benutzeroberfläche (TUI) <tui>` für die
Arbeit mit einzelnen Klienten optimiert ist, bietet die Kommandozeile (CLI)
Werkzeuge für die Automatisierung von wiederkehrenden Aufgaben und die
Bearbeitung von Daten für mehrere Klienten gleichzeitig.

Alle hier gezeigten Befehle können in Skripten verwendet werden, um
Arbeitsabläufe zu automatisieren.

Klienten hinzufügen (``new-client``)
------------------------------------

Stell dir vor, du hast eine CSV-Datei exportiert, z.B. aus WebUntis. Anstatt
die Daten manuell einzugeben, können wir sie direkt importieren.

Eine Beispieldatei
(`samplewebuntisfile.csv <../_static/samplewebuntisfile.csv>`_)
kannst du hier herunterladen. Speichere sie in deinem Arbeitsverzeichnis.

**Beispiel:** Importiere einen Klienten namens "MustermMax1" aus dieser
CSV-Datei und weise ihn der "TutorialSchule" zu.

.. code-block:: console

  $ edupsyadmin new-client --csv "./samplewebuntisfile.csv" \
      --name "MustermMax1" --school TutorialSchule


- ``--csv``: Pfad zu einer CSV-Datei (z.B. aus WebUntis).

- ``--name``: Der genaue Name des Klienten, wie er in der "name"-Spalte der
  CSV-Datei steht. Dieser Parameter wählt die zu importierende Zeile aus.

- ``--school``: Der Kurzname der Schule, wie er in der
  :doc:`../tutorial/configuration` festgelegt wurde.

- ``--keep-file``: Standardmäßig wird die CSV-Datei nach dem Import gelöscht.
  Diese Option verhindert das.

**Interaktives Anlegen (eines einzelnen Klienten):** Wenn du ``new-client``
ohne Argumente aufrufst, öffnet sich die TUI, um einen neuen Klienten
anzulegen.

Klienten bearbeiten (``set-client``)
------------------------------------

Mit diesem Befehl können die Daten eines oder mehrerer Klienten geändert
werden.

**Interaktive Bearbeitung (einzelner Klient):** Wenn du ``set-client`` nur mit
einer ID aufrufst, öffnet sich die TUI, um diesen einen Klienten zu bearbeiten.

.. code-block:: console

    $ edupsyadmin set-client 2

**Bearbeitung per Kommandozeile (mehrere Klienten):** Stell dir vor, zum neuen
Schuljahr führst du in einem kurzen Zeitraum viele LRSt-Testungen durch und
möchtest für eine Gruppe Nachteilsausgleich und Notenschutz eintragen. Das wäre
in der TUI viel Klickarbeit. Mit einem Befehl erledigst du das für mehrere auf
einmal.

**Beispiel:** Setze für die Klienten mit den IDs 1, 2 und 5 den
Nachteilsausgleich für die Schriftgröße und einen Zeitzuschlag von 25%.

.. code-block:: console

    $ edupsyadmin set-client 1 2 5 --key-value-pairs "nta_font=1" "nta_zeitv_vieltext=25"

- ``client_ids``: Eine oder mehrere IDs von Klienten, die bearbeitet werden
  sollen.

- ``--key-value-pairs``: Eine Liste von Schlüssel-Wert-Paaren.

- Für Wahr/Falsch-Felder steht ``1`` für "wahr" und ``0`` für "falsch".


Klienten für neues Schuljahr kopieren (``copy-client``)
-------------------------------------------------------

Wenn ein Klient auch im darauffolgenden Schuljahr weiter betreut wird, kann sein
Datensatz mit ``copy-client`` in das neue Schuljahr kopiert werden.

Standardmäßig werden dabei die Sitzungszähler (``min_sessions`` und
``n_sessions``) auf ``0`` zurückgesetzt und das Schuljahr auf das aktuelle
(oder das angegebene) Schuljahr gesetzt. Alle anderen Daten bleiben erhalten.

**Beispiel:** Kopiere den Klienten mit der ID 1 in das Schuljahr 2026/27:

.. code-block:: console

    $ edupsyadmin copy-client 1 --to-academic-year 2026/27

- ``client_id``: Die ID des Klienten, der kopiert werden soll.

- ``--to-academic-year``: Das Ziel-Schuljahr (Standard: aktuelles Schuljahr).

- ``--keep-sessions``: Behält die bisherigen Sitzungszähler bei, anstatt sie auf
  ``0`` zurückzusetzen.

.. code-block:: console

    $ edupsyadmin copy-client 1 --keep-sessions


Klienten anzeigen (``get-clients``)
-----------------------------------

Dieser Befehl zeigt entweder eine Übersicht aller Klienten oder die
Detailansicht für einen einzelnen Klienten an. Bei der Übersicht aller Klienten
wird standardmäßig nur das aktuelle Schuljahr angezeigt.

-   **Übersicht anzeigen**:

    .. code-block:: console

        $ edupsyadmin get-clients

-   **Interaktive Übersicht**: Für eine sortier- und filterbare Tabelle,
    verwende die ``--tui`` Option.

    .. code-block:: console

        $ edupsyadmin get-clients --tui

-   **Alle Schuljahre**: Um auch ältere Einträge anzuzeigen, verwende
    ``--academic-years`` mit einem Wert oder die ``--all-academic-years``
    Option.

    .. code-block:: console

        $ edupsyadmin get-clients --tui --all-academic-years
        $ edupsyadmin get-clients --tui --academic-years "2024/25" "2023/24"

-   **Nur aktive Klienten**: Um nur aktive Fälle anzuzeigen (bei denen
    ``case_active`` wahr ist), verwende die Option ``--active``.

    .. code-block:: console

        $ edupsyadmin get-clients --active

-   **Gefilterte Daten exportieren**:

    .. code-block:: console

        $ edupsyadmin get-clients --nta-nos --schools TutorialSchule --out "gefilterte_liste.csv"

-   **Details für einen einzelnen Klienten**:

    .. code-block:: console

        $ edupsyadmin get-clients --client-id 2


Dokumentation erstellen (``create-documentation``)
--------------------------------------------------

Auch hier kann die Kommandozeile die Arbeit beschleunigen, wenn Dokumente für
viele Fälle gleichzeitig erstellt werden müssen.

- ``client_id``: Eine oder mehrere IDs von Klienten, für die die Dokumentation
  erstellt werden soll. Die Daten dieser Klienten werden aus der Datenbank
  geladen und zum Ausfüllen der Formulare verwendet.

- ``--form-set``: Der Name eines Formular-Sets, das in der Konfigurationsdatei
  definiert ist. Ein Formular-Set ist eine Sammlung von Pfaden zu
  PDF-Formularen oder Liquid-Vorlagen, die gemeinsam ausgefüllt werden sollen.

- ``--form-paths``: Eine Liste von Pfaden zu den Formulardateien, die
  ausgefüllt werden sollen. Dies können PDF-Formulare oder Textdateien sein,
  die `Liquid-Vorlagen <https://jg-rp.github.io/liquid/syntax/>`_ enthalten.

- ``--inject-data``: Eine Liste von Schlüssel-Wert-Paaren im Format
  ``key=value``. Diese Option kann verwendet werden, um vorhandene Daten der
  Klienten (temporär nur für diesen Ausfüllvorgang) zu überschreiben oder neue
  Schlüssel-Wert-Paare hinzuzufügen, die in den Formularen verwendet werden
  können.

- ``--password``: Passwort zur Verschlüsselung der erstellten PDF-Dateien
  (AES-256). **Hinweis:** Aus Sicherheitsgründen wird empfohlen, diesen
  Parameter *nicht* zu verwenden und stattdessen die interaktive Abfrage zu
  nutzen, damit das Passwort nicht in der Befehlshistorie deines Terminals
  gespeichert wird.

- ``--no-encryption``: Deaktiviert die Verschlüsselung der ausgefüllten
  PDF-Formulare.

- ``--tui``: Öffnet die TUI (Text User Interface) für eine interaktive
  Formularausfüllung. Wenn diese Option verwendet wird, sind die Argumente
  ``client_id``, ``--form-set``, ``--form-paths`` und ``--inject-data`` nicht
  relevant, da die Auswahl interaktiv erfolgt.

.. code-block:: console

    $ edupsyadmin create-documentation 1 2 --form-set lrst --inject-data "today_date_de=16.10.2025"

Klienten löschen (``delete-client``)
------------------------------------

Löscht einen (oder mehrere) Klienten unwiderruflich aus der Datenbank.

.. code-block:: console

    $ edupsyadmin delete-client 1 2

Aktenvernichtung prüfen (``check-shredding``)
---------------------------------------------

Schulpsychologische Unterlagen unterliegen vorgeschriebenen
Aufbewahrungsfristen (in der Regel 3 Jahre nach Verlassen der Schule). Der
Befehl ``check-shredding`` durchsucht die Datenbank nach Klienten, deren
Vernichtungsdatum erreicht oder überschritten ist.

**Übersicht anzeigen:** Gibt eine formatierte Tabelle aller fälligen Klienten
aus:

.. code-block:: console

    $ edupsyadmin check-shredding

**Optionen:**

- ``--as-of-date``: Prüft den Status zu einem bestimmten Stichtag im Format
  ``YYYY-MM-DD`` (Standard: heutiges Datum).

  .. code-block:: console

      $ edupsyadmin check-shredding --as-of-date 2026-12-31

- ``--show-unset``: Zeigt zusätzlich Klienten an, für die noch kein
  Vernichtungsdatum berechnet werden konnte (z.B. weil keine Klassenstufe
  hinterlegt ist).

  .. code-block:: console

      $ edupsyadmin check-shredding --show-unset

- ``--schools``: Filtert die Prüfung nach bestimmten Schulen.

  .. code-block:: console

      $ edupsyadmin check-shredding --schools TutorialSchule

- ``--out``: Exportiert das Ergebnis als CSV-Datei.

  .. code-block:: console

      $ edupsyadmin check-shredding --out shred_kandidaten.csv

- ``--ids-only``: Gibt nur die IDs der fälligen Klienten aus (eine ID pro
  Zeile):

  .. code-block:: console

      $ edupsyadmin check-shredding --ids-only

Verschlüsselung aktualisieren (``rotate-key``)
----------------------------------------------

Wenn du dein Passwort in der Konfiguration (``edit-config``) geändert hast,
werden neue Daten mit dem neuen Passwort verschlüsselt. Bestehende Daten
bleiben mit dem alten Passwort verschlüsselt, aber weiterhin lesbar.

Mit dem Befehl ``rotate-key`` kannst du alle Daten in der Datenbank
vollständig auf das aktuellste Passwort umstellen. Dies ist eine gute
Sicherheitspraxis.

.. code-block:: console

    $ edupsyadmin rotate-key

Nach der Re-Verschlüsselung wirst du gefragt, ob alte, nun nicht mehr
benötigte Schlüssel aus deinem Schlüsselspeicher (Keyring) gelöscht werden
sollen. Wenn du dies bestätigst, wird nur noch dein aktuelles Passwort
benötigt, um auf alle Daten zuzugreifen.

PDF-Formulare für den Druck vorbereiten (``flatten-pdfs``)
----------------------------------------------------------

Für das Drucken ist es manchmal notwendig, ausgefüllte PDF-Formulare so zu
speichern, dass die Felder nicht mehr bearbeitet werden können. Diesen Vorgang
nennt man "Flattening".

**Beispiel:** Bereite zwei Formulare für den Druck vor.

.. code-block:: console

   $ edupsyadmin flatten-pdfs ./formular1_ausgefuellt.pdf ./formular2_ausgefuellt.pdf

- ``--password`` (oder ``-p``): Passwort zum Entschlüsseln der Eingabe-PDFs
  und zum Verschlüsseln der Ausgabe-PDFs. **Hinweis:** Aus Sicherheitsgründen
  wird empfohlen, diesen Parameter *nicht* zu verwenden und stattdessen die
  interaktive Abfrage zu nutzen, damit das Passwort nicht in der
  Befehlshistorie deines Terminals gespeichert wird.

Ein neues, für den Druck aufbereitetes PDF mit dem Präfix ``print_`` wird
erstellt (z.B. ``print_formular1_ausgefuellt.pdf``).
