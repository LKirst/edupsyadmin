Update
======

.. caution::

    Wenn du mit einem bestehenden Datensatz updatest, informiere dich
    vorher, ob von deiner Version auf die neue Version sogenannte "breaking
    changes" durchgeführt wurden, d.h. Änderungen, die zu Inkompatibilitäten
    von deiner Datenbank zur neuen Version der App führen.

    Ein verlässlicher Hinweis dafür, dass keine breaking changes durchgeführt
    wurden und einem Update mit Migration der Daten nichts im Wege steht, ist
    dass sich die erste Ziffer in der Version nicht von der installierten auf
    die neue Version geändert hat. Das kannst du auf `PYPI
    <https://pypi.org/project/edupsyadmin/#history>`_ prüfen.

Um keine Dateien zu überschreiben, hat edupsyadmin in Versionen vor 9.0.0 für
jede Version einen eigenen Unterordner für Konfigurationsdatei und Datenbank
erstellt. Seit Version 9.0.0 liegen diese Daten in einem stabilen Ordner,
damit bei Updates keine manuellen Schritte mehr nötig sind.

.. note::

    **Update von älteren Versionen (< 9.0.0) auf Version 11.0.0 oder neuer:**

    Ab Version 11.0.0 wurde die automatische Migration aus den alten
    versionsabhängigen Unterordnern (``<= 8.2.1``) sowie für alte
    Keyring-Einträge (``< 8.0.0``) entfernt. Wenn du noch von einer Version
    vor 9.0.0 aktualisierst (oder seit Version 8.0.0 nie dein Passwort neu
    gespeichert bzw. rotiert hast), führe zunächst ein Zwischen-Update auf
    Version ``10.5.0`` durch:

    .. code-block:: console

       $ uv tool install "edupsyadmin==10.5.0" --python 3.15
       $ edupsyadmin info

    Falls du von einer Version vor 8.0.0 kommst und dein Passwort seither nicht
    geändert hast, führe unter Version ``10.5.0`` außerdem einmalig
    ``edupsyadmin rotate-key`` aus (oder speichere dein Passwort in
    ``edupsyadmin edit-config`` neu), bevor du auf Version 11.0.0 aktualisierst.

    Falls du bereits versehentlich Version 11.0.0 gestartet hast und dabei eine
    neue Beispiel-Konfiguration angelegt wurde, lösche diese neu angelegte
    ``config.yml`` (und ggf. eine leere ``edupsyadmin.db``), bevor du Version
    ``10.5.0`` startest, damit deine bisherigen Daten aus dem Versions-Ordner
    übernommen werden.

Bei jedem Update, das eine Datenbank-Migration erfordert, erstellt edupsyadmin
automatisch ein Backup der Datenbank unter ``edupsyadmin.db.bak`` im selben
Ordner.

.. warning::

    Backups müssen manuell gelöscht werden, sobald das Update erfolgreich
    abgeschlossen wurde, um den Datenschutz zu gewährleisten. Wenn zum
    Beispiel ein Klient gelöscht wird, bleibt dessen Datensatz im Backup
    weiterhin bestehen, bis die Backup-Datei gelöscht wird.

Überprüfe mit folgendem Befehl, wo deine Dateien liegen und ob ein Backup
existiert:

.. code-block:: console

   $ edupsyadmin info

Update der App
--------------

Aktualisiere vor dem Update uv und python:

.. tab-set::
    :sync-group: update-os

    .. tab-item:: Windows
        :sync: windows-os

        .. code-block:: console

           $ winget upgrade uv
           $ uv python upgrade

    .. tab-item:: macOS und Linux
        :sync: macos-linux-os

        .. code-block:: console

           $ uv self update
           $ uv python upgrade


Nun aktualisiere edupsyadmin mit:

.. code-block:: console

   $ uv tool upgrade edupsyadmin --python 3.15

Mit ``edupsyadmin --version`` kannst du überprüfen, welche Version von
edupsyadmin jetzt installiert ist.

Sofern du bereits Version 9.0.0 oder neuer verwendet hast, liegen deine Daten
bereits am stabilen Speicherort und müssen nicht manuell verschoben werden;
eventuell nötige Datenbank-Migrationen führt edupsyadmin beim nächsten Start
automatisch aus.
