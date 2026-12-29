## 11.0.0a0 (2026-12-29)

### BREAKING CHANGE

- Removed automatic migration from pre-v9 versioned directories and deleted edupsyadmin.migration_fs. Users ugrading from < v9 must run `edupsyadmin 10.5.0` once or copy their files to the stable paths manually.
- Pre-v8.0 unversioned keyring entries are no longer read. Users upgrading from < v8 without must install edupsyadmin==10.5.0 and run `edupsyadmin rotate-key` or re-save their password in `edupsyadmin edit-config` before upgrading to v11.

### Refactor

- **api**: remove legacy migration_fs path migration
- **encrypt**: remove legacy keyring parsers and OLD_KDF_ITERATIONS

## 10.5.0 (2026-12-17)

### Feat

- **tui**: show client age at the top of editclient tui
- **db**: validate class_int more carefully before deriving shredding_date

### Fix

- **db**: explicitly set nullable=False for lrst_last_test_date_encr

## 10.4.0 (2026-12-08)

### Feat

- **taetigkeitsbericht**: also show count for clients without a taetigkeitsbericht keyword

### Fix

- **setup-demo**: make sure setup-demo doesn't touch the real config or db
- **shellscripts**: update shellscripts to reflect new api

### Perf

- **encrypt**: time the key retrieval if logging level is debug

## 10.3.1 (2026-12-04)

### Fix

- **api**: pass --active filter from tui to overview code

### Refactor

- **taetigkeitsbericht**: vectorize categories, validate inputs, use logging

## 10.3.0 (2026-11-29)

### Feat

- **api**: add filter for active clients

### Refactor

- **api**: refactor for readability
- **api**: add get_client helper

## 10.2.2 (2026-11-26)

### Fix

- **fill_form**: update python-liquid code to v3

### Refactor

- **cli**: refactor new_client command for readability

## 10.2.1 (2026-11-16)

### Fix

- **lgvt**: round the rohwert, not the percentile

### Refactor

- **config**: switch to py-yaml12
- **tui**: remove unnecessary model_dump

## 10.2.0 (2026-11-12)

### Feat

- **cli**: add check-shredding command

### Fix

- **tui**: remove sort by school

## 10.1.1 (2026-10-29)

## 10.1.0 (2026-10-27)

### Feat

- **tui.editconfig**: show spinner while saving
- **tui.clients_overview**: use the available space more effectively
- **api.managers**: reduce the number of columns that are shown by default

### Fix

- **editconfig**: only touch the keyring if pw, uid or username are changed
- **reports**: use io.BytesIO to pass the plots to reportlab
- **cli.create_documentation**: only normlize out_dir if value is passed
- **cli**: scrub both name and names from logging
- **cli**: normalize output path for create-documentation
- **cli**: make new-client csv import more robust
- **tui**: prevents clicks on an empty header
- **mk-report**: respect the output_dir from config
- **editconfig**: make editconfig more robust
- **taetigkeitsbericht**: get school column for taetigkeitsbericht

### Refactor

- use python 3.15 lazy imports
- upgrade to python 3.15

## 10.0.1 (2026-09-28)

### Fix

- **db**: validate client_id

## 10.0.0 (2026-09-27)

### BREAKING CHANGE

- CLI flags now consistently use kebab-case (e.g. --key-value-pairs, --config-path, --database-url) and list-taking options are pluralized (e.g. --school -> --schools, client_id -> client_ids)

### Feat

- **cli.commands**: accept multiple values for name in new-client

### Refactor

- **cli**: standardize options to kebab-case and pluralize names

## 9.3.0 (2026-09-20)

### Feat

- **db**: add validator for record_academic_year
- **db**: add record academic year to db

### Fix

- **lgvt**: correctly clamp z values for plots
- **lgvt**: handle conversion of PR=0 to a T value

## 9.2.0 (2026-09-09)

### Feat

- **tui**: add suggester to taet_key entry

### Refactor

- address ruff errors
- move all imports to the top

## 9.1.0 (2026-07-06)

### Feat

- **db.clients**: allow an override of class_int
- **api.flatten_pdf**: allow flattening an encrypted pdf
- **api.fill_form**: make pdf encryption the default
- **api.fill_form**: add empty page at the end of files with odd number of pages when merging pdfs
- **api.fill_form**: merge fill_form pdf output

### Fix

- **tui**: pass the password through to fill_form
- **api**: always round up at .5 when rounding
- consistently normalize paths
- **api.lgvt**: normalise paths
- **cli**: remove old library argument from flatten_pdfs
- **db.column_types**: remove sensitive data from encrypteion error logs
- **api.fill_form**: use PdfWriter.append instead of PdfWriter.add_page in a loop
- **api.types**: remove redundant validator from pydantic ClientRecord model
- resolve type error in fill-form and migrate CLI command
- **api.cft_report**: display the total sums of raw scores in the cli

### Refactor

- **api**: modularize pdf flattening into a dedicated package
- **api.flattening**: refactor for readability
- **api.fill_form**: support radio buttons in pypdf form filling implementation and consolidate filling logic
- **api.flattening**: remove alternative flattening implementations
- **api**: replace TypedDict with Pydantic models for client data
- remove add_convenience_data and update tests and docs
- introduce ClientRecord and ClientView for convenience data

### Perf

- remove pandas from scripts that do not need it and use lazy imports
- **api.exceptions**: move exceptions to separate file

## 9.0.0 (2026-05-04)

### Feat

- **api.flatten_pdf**: add a pypdf flattening implementation that works with checkboxes, multiline text input and radio buttons

### Fix

- **cli**: do not access keyring for flatten-pdfs
- **api.flattening.flatten_pypdf**: improve field attribute resolution and resource cloning
- **api.flattening.flatten_pypdf**: convert non-ASCII characters into octal escapes for flattening
- **api.flattening**: fix issue with type checks and with lazy import
- **config**: resolve LGVT configuration type errors

### Refactor

- **api**: replace dataframe_image with native ReportLab tables
- **api**: improve PDF reports and Tätigkeitsbericht report type safety
- **api.fill_form**: refactor for better readability
- **api.add_convenience_data**: remove unnecessary casts and simplify date conversions
- **db.clients**: extract gender validation and class int extraction into functions
- **db**: move custom types and converters out of clients.py
- refactor: consolidate batch form-filling logic and improve TUI reporting

## 9.0.0a0 (2026-04-16)

### BREAKING CHANGE

- Form field names need to change, for example: birthday_encr_de > birthday_de and lrst_last_test_date_encr_de > lrst_last_test_date_de

### Feat

- **api.add_convenience_data**: mark changing the _add_dates function change in 9fb38da as breaking change
- add configurable template and output directories
- log number of entries in database before get_clients and tui
- **api**: replace pyfpdf with reportlab and unify report output code
- **api.fill_form**: add aliases for encrypted fields during form filling
- **db.clients**: encrypt nta and nos string fields
- **info**: show the backup path in info
- migrate to version-less stable paths for config and data
- move encryption salt to database metadata
- encrypt all client date fields and standardize presentation
- encrypt class_name and class_int columns

### Fix

- **db.clients**: set encrypted text fields to non-nullable in clients model
- **api.setup_demo**: use the same school as in sampleconfig.yml to prevent tui crash
- **api.migration**: ensure database migrations respect custom salt and encryption is ready for migrations
- **alembic**: support custom paths in salt migration
- **alembic**: modify migrations to handle NULL values more robustly
- **api.migration**: stamp legacy databases correctly with the initial migration
- secure database schema by enforcing NOT NULL on encrypted columns
- standardise encrypted field types and null handling
- **cli**: scrub sensitive data from logs

### Refactor

- **api.flatten_pdf**: refactor for readability and easier testing
- make the code more pythonic
- **tui.editconfig**: split application logic from the UI component definitions
- **tui.editconfig**: refactor for readability
- **tui**: remove duplicate code and standardize name of ctrl+q binding
- **api.managers**: allow single column strings as an argument to get_clients_overview
- **api.fill_form**: refactor fill_form for readability
- **core.logger**: update type hints to reflect recent changes
- replace hardcoded srings with StrEnum for type safety
- **core.logger**: properly register custom Logger class
- **db.clients**: remove validators that did nothing
- **py.typed**: move py.typed to the intended location
- add some new pre-commit hooks and fix issues the hooks raise
- **api.managers**: consolidate client data retrieval
- **api.managers**: optimize get_all_clients_df using sqlalchemy core
- **api.managers**: remove redundant code
- **taetigkeitsbericht_from_db**: query only required columns
- remove deprecated v7 to v8 encryption migration command

### Perf

- **api.migration**: only create db backup when a migration is required

## 8.2.1 (2026-03-08)

### Refactor

- add ClientData TypedDict and enhance type hinting

## 8.2.0 (2026-03-08)

### Feat

- **db.clients**: add variable case_active to database

## 8.1.5 (2026-03-02)

### Refactor

- **api**: improve session management, metadata caching, and ORM consistency
- **cli**: deprecate migrate-encryption command

## 8.1.4 (2026-02-27)

### Fix

- **tui.editconfig**: move config saving and key derivation to background workers

### Perf

- **cli**: add flatten-pdfs to commands that don't require db migration

## 8.1.3 (2026-02-23)

### Fix

- **tui**: prevent flickering because logs interfere with the TUI

## 8.1.2 (2026-02-23)

### Fix

- **pyproject.toml**: require textual > 8.0.0

## 8.1.1 (2026-02-21)

### Fix

- **api.managers**: move creating tables out of ClientManager.__init__ and rely on alembic

### Refactor

- **api**: rename get_data_raw to get_all_clients_df

## 8.1.0 (2026-02-21)

### Feat

- implement automated migrations with a clean initial script

### Fix

- add key roatation tests and fix versioned key cleanup

## 8.0.6 (2026-02-13)

### Fix

- **shellscripts**: update shellscripts

## 8.0.5 (2026-02-12)

### Fix

- **db.clients**: set datetime_lastmodified correctly by separating before_insert from before_update

## 8.0.4 (2026-02-10)

### Fix

- **tui**: fix type issues

### Refactor

- **db.clients**: enhance Client model maintainability and type safety

## 8.0.3 (2026-02-09)

### Fix

- **tui.edit_client**: set defaults in _get_empty_client_dict
- **tui.clients_overview**: keep first_name and last_name in string format for sorting

## 8.0.2 (2026-02-06)

### Fix

- **tui.dialogs**: add CSS

## 8.0.1 (2026-02-06)

### Fix

- **db.clients**: improve error handling for casting to int
- **cli.commands.mk_report**: remove unused arguments

### Refactor

- **cli**: make the parsing of key-value strings from the cli more robust

## 8.0.0 (2026-02-05)

### Feat

- make error messages during migration more informative but don't print out sensitive information
- **encryption**: implement versioned keyring storage for keys
- **cli.commands.migrate_encryption**: use getpass for old password and verify old password

### Fix

- **api.migration**: resolve missing keys error and enforce re-encryption
- **encrypt**: prevent key loss during keyring update race condition
- **tui**: normalize form paths
- use 'raise exception from e' clause
- **db.clients**: making validation less strict for lrst_diagnosis_encr for migration
- **api**: no longer iterate over string as if it was a list
- require client_id(s) with create_documentation

### Refactor

- **api.migration**: lower batch size to 50 and improve per-batch key/session handling
- **migrate_encryption**: make GC explicit
- **core**: separate core and utils code
- **db.clients**: raise error from underlying error in except

## 8.0.0a0 (2026-02-02)

### BREAKING CHANGE

- Switching subcommands to kebab-case
- Encryption now uses pre-derived keys stored in keyring instead of deriving keys on-the-fly from passwords. CLI now accepts only a single config file. Migration command added to re-encrypt existing databases.

### Feat

- **encryption**: implement key rotation using MultiFernet and add rotate-key command

### Fix

- correct demo seup and respect config UID

### Refactor

- **pyproject.toml**: remove unneeded ruff ignore
- use pathlib where applicable
- use pathlib and rename variable shadowing a python builtin
- fix typing issues
- **cli**: modularise command structure and switch subcommands to kebab-case
- migrate to key-based encryption and simplify API

## 7.13.3 (2026-01-18)

### Fix

- **tui.edit_client**: handle cancel edit correctly

### Perf

- **tui**: only reload values, not widgets

## 7.13.2 (2026-01-16)

### Fix

- **cli**: correctly handle list-based config_path

## 7.13.1 (2026-01-12)

### Fix

- **tui.edit_client**: remove superfluous "__None__" for Select widgets

## 7.13.0 (2026-01-11)

### Feat

- **tui**: add functionality to delete client to the TUI

### Fix

- fix typing issues
- make fill_form tui tests stable

## 7.12.1 (2026-01-02)

### Refactor

- fix some typing issues

## 7.12.0 (2026-01-02)

### Feat

- add create documentation widget for TUI

### Fix

- **api.setup_demo**: update the alias / function hint
- **tui.editconfig**: tui was not saving all data entered for the config

### Refactor

- **tui.edit_client**: refactor for readability, remove redundancy and fix type hints

## 7.11.3 (2025-12-28)

### Fix

- **tui.edit_client_app**: close app if edit is cancelled

### Refactor

- **cli**: move --database_url to common arguments

## 7.11.2 (2025-12-19)

### Fix

- **tui.clients_overview**: retain the ordering of the table when reloading the table

## 7.11.1 (2025-12-18)

### Fix

- make setup_demo use the correct config and reuse existing keyring entry for demos

## 7.11.0 (2025-12-12)

### Feat

- **api.setup_demo**: suggest alias for demo setup
- make the same filters available for edupsyadmin tui as for edupsyadmin get_clients
- add a setup_demo command to cli

### Fix

- **tui**: move bindings to the application level

## 7.10.1 (2025-11-27)

### Fix

- **tui.edupsyadmintui**: fix issue with adding new client from `edupsyadmin tui`
- **tui.edit_client**: fix handling of None values in Select widgets

## 7.10.0 (2025-11-25)

### Feat

- restore TUI use when using set_client without key-value pairs and using Select widgets
- **tui.edit_client**: use select widgets in edit_client
- add `edupsyadmin tui` command that combines an overview with an edit_client view

### Fix

- **tui.edit_client**: handle initial None values in Select widgets correctly
- restore the functionalitiy of the --columns option for get_clients
- make cft report available through mk_report

### Refactor

- **api.add_convenience_data**: refactor for readability
- **edupsyadmintui**: remove pane for sessions (for now)

## 7.9.3 (2025-11-16)

### Fix

- fix edit_config TypeError and improve tui/cli testing

## 7.9.2 (2025-11-15)

### Fix

- **cli**: fix typing

## 7.9.1 (2025-11-14)

### Fix

- **cli**: fix type hints

## 7.9.0 (2025-11-12)

### Feat

- **tui.clientsoverview**: add reloading keybinding

### Fix

- **db.clients**: fix issue with typing

### Refactor

- **cli**: show available sets when form_set value is not in config

## 7.8.2 (2025-11-10)

### Fix

- add validation for nta_struktur and improve error message for check of taet_key_encr

## 7.8.1 (2025-11-09)

### Fix

- require only python >=3.13 but instruct user to install with --python 3.14

## 7.8.0 (2025-11-09)

### Feat

- **editconfig**: improve layout for edit_config TUI
- replace --show_notes with a --columns option to allow flexible selection of columns

### Fix

- **managers**: improve handling large numbers of db entries

## 7.7.0 (2025-10-29)

### Feat

- **info**: print info in a rich table

## 7.6.0 (2025-10-28)

### Feat

- add option to display notes_encr in get_clients

## 7.5.0 (2025-10-26)

### Feat

- **cli**: allow the injection or overriding of variables before filling a form
- **api.managers**: allow selecting several schools in get_clients
- validate lrst_last_test_by_encr and lrst_last_test_date_encr in TUI

### Fix

- **cli**: fix issue with lazyloading client db metadata

### Refactor

- **tui.editclient**: improve TUI layout and handling of cancel

## 7.4.0 (2025-10-20)

### Feat

- add filter option to get_clients for school filter

### Fix

- **data.sampleconfig.yml**: set debugging level to INFO by default

### Refactor

- move cli code from managers.py to cli.py
- **cli**: move command functions to the top of the file to improve readability

## 7.3.0 (2025-10-14)

### Feat

- **tui.editclient**: add key binding for save
- allow setting paths to lgvt convenience files in the config

### Fix

- **cli.py**: respect logging level from config

## 7.2.0 (2025-10-09)

### Feat

- add 'andere' as an option for lrst_last_test_by_encr

### Fix

- **tui.editconfig**: add back title to config editor

## 7.1.0 (2025-10-07)

### Feat

- **api.managers**: improve the formatting of output for get_clients with --client_id
- accept several client_id values for create_documentation

### Fix

- **api.managers**: correctly import telephone numbers from csv

## 7.0.0 (2025-10-06)

### BREAKING CHANGE

- The database now includes two integer variables to describe sessions: min_sessions and n_sessions. The float variable h_sessions is removed.
- Rename and encrypt lrst_last_test_date > lrst_last_test_date_encr and lrst_last_test_by > lrst_last_test_by_encr.
- The name and type of two variables has changed: lrst_diagnosis > lrst_diagnosis_encr, keyword_taetigkeitsbericht > keyword_taet_encr
- The data type of nta_nos_end_grade has changed from String to Integer in the database.

### Feat

- allow the user to set mappings for csv imports in config.yml
- **api.taetigkeitsbericht_from_db**: update the taetigkeitsbericht code to use n_sessions and min_sessions and from config nstudents
- use a min_sessions and n_sessions variable instead of a h_sessions variable
- **db.clients**: encrypt lrst_last_test_date_encr and lrst_last_test_by_encr
- **api.managers**: validate keys in edit_client
- **db.clients**: encrypt lrst_diagnosis_encr and keyword_taet_encr

### Fix

- **db.clients**: fix spelling mistake
- **db.clients**: correct the data type of nta_nos_end_grade and pass only bool to _update_nachteilsausgleich

### Refactor

- **tui.editconfig**: refactor to use compound widgets
- **core.encrypt**: change misleading variable name
- improve type hints
- **core.config**: refactor to use pydantic and simplify to a single configuration file
- **api.managers**: remove unused function

## 6.3.0 (2025-09-18)

### Feat

- **api.managers**: improve error messages when user input is incorrect

## 6.2.0 (2025-09-18)

### Feat

- **tui.editconfig**: add nstudents to school config
- **tui**: add cancel and delete buttons, validation, and bindings
- add option to display clients overview with textual DataTable

### Fix

- **tui.editconfig**: fix crash when deleting items in config_editor
- **sampleconfig.yml**: add nstudents
- **tui**: add missing await, refactor containers and bindings, add test
- **api.managers**: run the ClientsOverview app

### Refactor

- **api.managers**: improve data handling and efficiency in managers

## 6.1.1 (2025-07-30)

### Fix

- **tui.editconfig**: increase the hight of RichLog widget to show all validation failure messages

## 6.1.0 (2025-07-27)

### Feat

- **tui.editclient**: validate lrst_diagnosis

## 6.0.0 (2025-07-23)

### Fix

- add the --min_per_ses parameter back to taetigkeitsbericht to estimate n_sessions correctly

## 6.0.0a1 (2025-07-23)

### Fix

- **tui.editconfig**: insert new form_sets after the last form_set
- **tui.editconfig**: allow adding a path right after renaming a form_set

## 6.0.0a0 (2025-07-22)

### BREAKING CHANGE

- edupsyadmin set_client now requires the flag --key_value_pairs before key-value pairs passed from the cli
- The renaming of ORM attributes nta_notes > nta_nos_notes and n_sessions > h_sessions requires a corresponding renaming of database columns.

### Feat

- **tui.editconfig**: allow adding a form_set
- **tui.editclient**: validate input to the school input widget
- accept multiple client_ids for set_client for bulk edits
- **tui.editclient**: use textual input validation for dates

### Fix

- **taetigkeitsbericht_from_db**: fix variable naming error
- **cli**: remove obsolete min_per_ses argument
- **taetigkeitsbericht_from_db**: accept h_sessions (hours) instead of n_sessions (number of arbitrarily long sessions)

### Refactor

- rename nta_notes > nta_nos_notes and n_sessions > h_sessions

## 5.1.0 (2025-07-15)

### Feat

- **add_convenience_data**: add workaround to fill lrst_last_test_by radio buttons

### Fix

- **editconfig**: do try to set password if password input widget has no value
- **managers**: replace python or with sqlalchemy or_
- **managers**: correct column names
- **cli**: set default value for key_value_pairs in set_client to None

## 5.0.0 (2025-07-14)

## 5.0.0b0 (2025-07-14)

### Fix

- **editclient**: handle checkboxes and bool values correctly
- **clients**: handle string end grade from config by converting it to int
- check what values were changed in the tui within the tui.editclient module
- **managers**: fix enter_client_cli to use only modified values
- **clients**: fix validates method for zeitverlängerung int from string
- **clients**: fix incorrect method name fromisoformat

## 5.0.0a1 (2025-07-13)

### Fix

- **tui.editclient**: set default None for client_id

## 5.0.0a0 (2025-07-13)

### BREAKING CHANGE

- adds lrst_last_test_by and nos_other cols and renames the lrst_last_test col

### Feat

- use tui.editclient for both new clients and editing clients
- move encryption calls to custom TypeDecorator
- **clients**: for gender, convert 'd' to 'x' and document the options f/m/x
- **tui.editclient**: check date input
- **tui.editclient**: hide class_int which is derived from class_name
- **tui.editclient**: hide fields that should not be set by the user
- **tui**: make some fields required and highlight them if no value is set
- **tui.editclient**: add tooltips
- handle all dates the same and add lrst_last_test_by and nos_other cols
- **tui.editconfig**: prevent overwriting an existing password
- **tui.editconfig**: call keyring.set_password when saving config
- **tui.editclient**: add float and date input widgets
- **tui.editconfig**: add password widget
- **tui.editconfig**: insert new schools after the last school
- **tui.editconfig**: close app when save button is pressed
- **tui.editconfig**: add tooltips
- **tui.editconfig**: allow adding paths to a form set
- **tui.editconfig**: allow end users to edit the school_key of an existing school entry
- **cli**: add the edit_config subcommand
- **tui.editconfig**: allow adding a new school to the config
- **tui.editconfig**: create tui to edit the config
- **tui.editclient**: suppress irrelevant keys for integer fields

### Fix

- **tui.editclient**: fix variable spelling
- **clients**: make the type of entry_date datetime.date
- **taetigkeitsbericht_check_key**: check_key demanded cli input when the key was not in the list of allowed keys
- **tui.editclient**: use DateInput and prevent dashes in the wrong position
- **add_convenience_data**: update add_convenience_data to reflect changes in data types to date
- **clients.py**: fix the constraint for lrst_last_test_by
- **clients.py**: fix the name of estimated_graduation_date in the constructor
- **tui.editclient**: fix spelling mistakes
- **tui.editconfig**: set encoding to utf-8
- **tui.editclient**: convert int input to int and handle non-character key presses
- pass missing arguments to the tui function

### Refactor

- refactor according to ruff rules
- **clients**: remove redundant code in __init__()
- **managers**: refactor for readability
- **managers**: remove redundant list of boolean db columns
- **clients**: remove redundant code in validates methods
- **managers**: use session.get instead of session.query for better readability
- move code without user I/O to core
- **tui.editclient**: read field names from the Client model
- **tui**: move tui code into its own submodule
- **cli.py**: fix import of importlib
- **fill_form.py**: improve type hint and add underscore for private method

## 4.0.0 (2025-06-10)

### BREAKING CHANGE

- adds a new column lrst_last_test to the database
- old databases will need to be upgraded by adding an nta_nos_end_grade and a nta_nos_end column
- the name of some fields added by the add_convenience_data function chages; removed the nta_measures and nos_measures generated by add_convenience data

### Feat

- **clients.py**: add lrst_last_test
- add nta_nos_end_grade column to the database
- add tui for editing clients

### Fix

- **add_convenience_data**: handle lrst_last_test=None
- **cli.py**: fix type hinting
- **clients.py**: fix type errors
- **add_convenience_data.py**: add lrst_last_test_de
- **managers.py**: convert 1 and 0 to bool in set_client
- **clients.py**: validate nta_zeitv_vieltext and nta_zeitv_wenigtext to turn strings into int
- **tui.py**: fix incorrect checkbox attribute and on_button_pressed call

### Refactor

- **reports.py**: improve type hints
- use fpdf2 (instead of fpdf2)
- correct import path for `__version__` to avoid potential import errors
- **encrypt.py**: remove superfluous type check
- **encrypt.py**: return a string from encrypt
- add type hints and improve docstrings
- make add_convenience_data consistent and document it better

## 4.0.0a0 (2025-04-08)

### BREAKING CHANGE

- add new variable to db model (nos_rs)
- several nta client attributes were renamed which will break any forms you used with edupsyadmin

### Feat

- **clients.py**: add nos_rs to db model
- add some nta attributes to clients, rename some, add setters and getters

### Fix

- **cli.py**: make lazy imports truly lazy
- **clients.py**: replace getters and setters with @validates functions
- **clients.py**: add correct column name to mapped_column calls with private attributes

### Refactor

- **cli.py**: use lazy import to speed up execution
- **config.py**: remove the option to use environment variables for config

## 3.3.1 (2025-03-20)

### Refactor

- change logging level from warning to lower level where possible

## 3.3.0 (2025-03-19)

### Feat

- **managers.py**: show all nta columns for get_clients

### Fix

- handle backslashes in windows paths for form_set
- **managers.py**: fix get_clients when used with a single client_id
- **cli.py**: remove duplicate logging

### Refactor

- **uv.lock**: update dependencies
- **add_convenience_data.py**: remove ns_zeugnisbemerkung

## 3.2.1 (2025-03-17)

### Fix

- **fill_form.py**: replace None with an empty string for fill_form
- **add_convenience_data.py**: allow None values for lrst_diagnosis
- **add_convenience_data.py**: correct spelling of Lese-Rechtschreib-Störung

## 3.2.0 (2025-03-17)

### Feat

- **add_convenience_data.py**: add lrst_diagnosis_long for forms
- add a delete_client subcommand to the cli

### Fix

- **shellscripts**: update lrst shellscripts
- **managers.py**: handle 0 and 1 instead of True/False for set_client
- **add_convenience_data.py**: remove automatic setting of nta_font
- **cli.py**: fix call of the delete_client subcommand

## 3.1.2 (2025-03-10)

### Fix

- **clients.py**: initialize nta boolean attributes properly

## 3.1.1 (2025-03-04)

### Fix

- **taetigkeitsbericht_check_key.py**: fix the path to the taetigkeitsbericht_categories file

## 3.1.0 (2025-03-03)

### Feat

- **clients.py**: add types of nta as new columns to database

### Refactor

- **managers.py**: show lrst_diagnosis in the overview
- expose core and init for imports of edupsyadmin
- remove obsolete shellscripts

## 3.0.0 (2025-02-24)

### BREAKING CHANGE

- the lrst_diagnosis variable is no longer encrypted and the taetigkeitsbericht keyword is now encrypted in the database

### Fix

- **lgvt.py**: change config_path to salt_path

### Refactor

- read taetigkeitsbericht keys from a csv file instead of ods
- encrypt gender and leave lrst_diagnosis unencrypted
- **clients.py**: change todo comment for lrst_diagnosis

## 2.0.1 (2025-02-17)

### Fix

- **cli.py**: use args.config_path[0] to copy the sample config if missing

## 2.0.0 (2025-02-11)

### BREAKING CHANGE

- the salt value will no longer be read from the config.yml file

### Feat

- **encrypt.py**: use a separate salt file instead of the config.yml
- add get_clients to the cli and managers.py

### Fix

- **cli.py**: change the default for --config to a list
- **encrypt.py**: add a missing f before a logging fstring
- use salt_path consistently

### Refactor

- **managers.py**: remove superfluous warning
- move the convert_config_to_dict function removed in the last commit to config.py

## 2.0.0b1 (2025-01-07)

## 2.0.0b0 (2025-01-06)

### Feat

- **add_convenience_data.py**: add schoolpsy_address_multiline to convenience data

### Fix

- handle the fact that config_path is a list not a string
- **sampleconfig.yml**: change the field name for uid from uid to app_uid

### Refactor

- **clients.py**: add nta arguments to the constructor for clients
- **test_encrypt.py**: use the mock_config fixture from conftest.py

## 1.0.0b0 (2025-01-04)

### BREAKING CHANGE

- new_client --csv now requires a --name argument

### Feat

- handle the extraction of a student from a webuntis csv with several rows

### Fix

- **encrypt.py**: don't load the config file in encrypt.py
- **cli.py**: handle config files correctly
- **cli.py**: catch KeyError exception when no app_username is set

### Refactor

- remove redundant scripts
- **fill_form.py**: raise FileNotFoundError
- refactor tests
- mock keyring for testing
- use importlib.resources.files instead of deprecated path
- **pyproject.toml**: change name of dependency group to bwbackend

## 1.0.0 (2025-01-06)

### Fix

- handle the fact that config_path is a list not a string

## 1.0.0b1 (2025-01-06)

### Feat

- **add_convenience_data.py**: add schoolpsy_address_multiline to convenience data

### Fix

- **sampleconfig.yml**: change the field name for uid from uid to app_uid

### Refactor

- **clients.py**: add nta arguments to the constructor for clients
- **test_encrypt.py**: use the mock_config fixture from conftest.py

## 1.0.0b0 (2025-01-04)

### BREAKING CHANGE

- new_client --csv now requires a --name argument

### Feat

- handle the extraction of a student from a webuntis csv with several rows

### Fix

- **encrypt.py**: don't load the config file in encrypt.py
- **cli.py**: handle config files correctly
- **cli.py**: catch KeyError exception when no app_username is set

### Refactor

- remove redundant scripts
- **fill_form.py**: raise FileNotFoundError
- refactor tests
- mock keyring for testing
- use importlib.resources.files instead of deprecated path
- **pyproject.toml**: change name of dependency group to bwbackend

## 1.0.0a2 (2024-12-19)

### Fix

- do input validation for school
- **managers.py**: normalize form paths
- use form_paths variable name consistently
- **cli.py**: make form_paths optional in create documentation
- **taetigkeitsbericht_from_db.py**: set pdflibs_imported when the libraries can be imported
- **add_convenience_data.py**: correct wrong dict key

## 1.0.0a1 (2024-12-16)

### Fix

- **teatigkeitsbericht_from_db.py**: make dataframe_image and fpdf truly optional
- change version in __version__.py back to string

### Refactor

- remove superfluous version from pyproject.toml

## 1.0.0a0 (2024-12-15)

### BREAKING CHANGE

- You will need to add schoolpsy data to your config.yml. See
the sampleconfig.yml in ./data/
- This will break imports and shellscripts that call edupsy_admin instead of edupsyadmin. This also changes the config path and the data path.

### Feat

- **add_convenience_data.py**: set nta_font to True if lrst_diagnosis is lrst or iLst
- accept sets of form files from config and add schoolpsy convenience data
- **cli.py**: copy sample config if config.yml does not exist
- add a flatten_pdfs function

### Fix

- **core**: explicitly set the encoding for config files to UTF-8
- change default and type hint for encrypted variables

### Refactor

- **.gitignore**: ignore .pypirc
- move code for creation of sample pdf to separate file
- update readme with new project name
- change the project name
- move the test.sqlite db to tmp_path
