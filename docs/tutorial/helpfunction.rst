Hilfe Funktion
==============

.. tip::

    Ich halte es für hilfreich, diesen Abschnitt als erstes zu lesen. Wenn
    er dich aber verwirrt, gehe erst zu den konreten Anwendungen und komme
    später zu diesem Kapitel zurück. Dann wird deutlicher sein, wofür die
    Hilfe Funktion nützlich ist.

Die ``--help`` Option ist eine nützliche Funktion, die dir dabei hilft, die
verschiedenen Befehle und Optionen des edupsyadmin-Tools zu verstehen.

Beispiel 1: Allgemeine Hilfe anzeigen
-------------------------------------

Um die allgemeine Hilfe für das edupsyadmin-Tool anzuzeigen, führe folgenden
Befehl aus:

.. code-block:: console

    $ edupsyadmin --help

Dies wird dir eine Übersicht über alle verfügbaren Optionen und Unterbefehle
anzeigen. Im Beispiel unten, sind die möglichen Unterbefehle markiert.

.. code-block:: console
   :emphasize-lines: 10-28

    $ edupsyadmin --help
    usage: edupsyadmin [-h] [-v] [-w WARN]
                   {check-shredding,copy-client,create-documentation,delete-client,edit-config,flatten-pdfs,get-clients,info,mk-report,new-client,rotate-key,set-client,setup-demo,taetigkeitsbericht,tui} ...

    options:
      -h, --help            show this help message and exit
      -v, --version         print version and exit
      -w, --warn WARN       logger warning level [WARN]

    subcommands:
      {check-shredding,copy-client,create-documentation,delete-client,edit-config,flatten-pdfs,get-clients,info,mk-report,new-client,rotate-key,set-client,setup-demo,taetigkeitsbericht,tui}
        check-shredding     Check database for clients due for document shredding
        copy-client         Copy a client to an academic year
        create-documentation
                            Fill a pdf form or a text file with a liquid template
        delete-client       Delete a client in the database
        edit-config         Edit app configuration
        flatten-pdfs        Flatten pdf forms
        get-clients         Show clients overview or single client
        info                Get useful information for debugging
        mk-report           Create a report for a given test type.
        new-client          Add a new client
        rotate-key          Re-encrypt all data with the current primary key
        set-client          Change values for one or more clients
        setup-demo          Create a sandboxed demo environment
        taetigkeitsbericht  Create a PDF output for the Taetigkeitsbericht
                            (experimental)
        tui                 Start the TUI


Die Hilfe zeigt uns, dass wir den edupsyadmin Befehl mit verschiedenen
Unterbefehlen zusammen ausführen (z.B. ``edupsyadmin info``, ``edupsyadmin
new-client``, ``edupsyadmin create-documentation``).

Beispiel 2: Hilfe für einen Unterbefehl anzeigen
------------------------------------------------

Um die Hilfe für einen bestimmten Unterbefehl anzuzeigen, verwende den Befehl
wie folgt:

.. code-block:: console

    $ edupsyadmin create-documentation --help

Dies wird dir die Optionen und Argumente für den ``create-documentation``
Unterbefehl anzeigen:

.. code-block:: console
   :emphasize-lines: 2,10,13

    $ edupsyadmin create-documentation --help
    usage: edupsyadmin create-documentation
       [-h] [--tui] [--form-set FORM_SET] [--form-paths [FORM_PATHS ...]]
       [--out-dir OUT_DIR] [--inject-data [INJECT_DATA ...]]
       [--password PASSWORD | --no-encryption]
       client_ids [client_ids ...]

    Fill a pdf form or a text file with a liquid template. Use --tui for interactive mode, or provide client_ids and form details for direct creation.

    positional arguments:
      client_ids            id(s) for the client(s) to fill forms for

    options:
      -h, --help            show this help message and exit
      --tui                 Open TUI for interactive form filling.
      --form-set FORM_SET   name of a set of file paths defined in the config file
      --form-paths [FORM_PATHS ...]
                            form file paths
      --out-dir OUT_DIR     output directory for filled forms (overrides the
                            default from the config file)
      --inject-data [INJECT_DATA ...]
                            key-value pairs in the format 'key=value'; this option
                            can be used to override existing key=value pairs or
                            add new key=value pairs
      --password, -p PASSWORD
                            password to encrypt filled PDF forms
      --no-encryption       do not encrypt the output PDF(s)

    Examples:
     # Open the TUI to interactively fill a form for client with ID 1
     edupsyadmin create-documentation 1 --tui

     # Fill PDF forms for the IDs 1 and 2 using the form set 'MyFormSet'
     edupsyadmin create-documentation 1 2 --form-set MyFormSet

     # Fill a text file for client with ID 2 using a specific form path
     edupsyadmin create-documentation 2 --form-paths "./path/to/template.txt"

     # Fill a form for client with ID 3, injecting custom data
     edupsyadmin create-documentation 3 --form-paths "./path/to/form.pdf" \
       --inject-data "key1=value1" "key2=value2"

     # Process multiple forms for client with ID 3 with different form paths
     edupsyadmin create-documentation 3 --form-paths "./path/to/form1.pdf" \
       "./path/to/form2.pdf"


Die Hilfe zeigt ``positional arguments``  und ``options``. Die positional
arguments sind Argumente, die du dem Unterbefehl in einer bestimmten
Reihenfolge übergeben musst. Die options sind hingegen optionale Parameter, mit
denen du das Verhalten des Unterbefehls beeinflussen kannst. Insgesamt siehst
du hier, dass der Unterbefehl "create-documentation" ein positional argument
(client_id) und mehrere optionale Optionen akzeptiert.
Argumente oder Optionen, die bei ``usage:`` in eckigen Klammern stehen, sind
optional. (Bei ``create-documentation`` gibt es noch die Besonderheit, dass
entweder ein ``form-set`` oder mindestens ein ``form-path`` angegeben werden
müssen.)
