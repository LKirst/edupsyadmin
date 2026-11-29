import inspect as py_inspect
import logging  # just for interaction with the sqlalchemy logger
from datetime import date
from typing import Any

from sqlalchemy import ColumnElement, create_engine, func, inspect, or_, select
from sqlalchemy.orm import Session, sessionmaker

from edupsyadmin.api.client_view import ClientView
from edupsyadmin.api.exceptions import ClientNotFoundError
from edupsyadmin.api.types import (
    ClientRecord,
    ShreddingCandidateRecord,
    ShreddingReport,
    ShreddingUnsetRecord,
)
from edupsyadmin.core.config import config
from edupsyadmin.core.logger import logger
from edupsyadmin.db import clients as clients_db

# Query column configurations for client overview
DEFAULT_OVERVIEW_BASE_COLUMNS: tuple[str, ...] = (
    "client_id",
    "case_active",
    "last_name_encr",
    "first_name_encr",
    "class_name_encr",
)

DEFAULT_OVERVIEW_EXTRA_COLUMNS: tuple[str, ...] = (
    "school",
    "notenschutz",
    "nachteilsausgleich",
    "lrst_diagnosis_encr",
    "keyword_taet_encr",
)

OVERVIEW_YIELD_PER: int = 100
SHREDDING_YIELD_PER: int = 100

# Names of all keyword arguments accepted by Client.__init__ (excluding self
# and primary key). copy_client() uses them to find out which attributes of an
# existiung client have to be passed to the constructor to create a copy.
_CLIENT_INIT_PARAMS: frozenset[str] = frozenset(
    k
    for k in py_inspect.signature(clients_db.Client.__init__).parameters
    if k not in ("self", "client_id")
)


def _resolve_overview_columns(
    columns: list[str] | str | None,
    colmap: dict[str, Any],
) -> list[str]:
    """Resolve and validate requested overview columns into an ordered list of names.

    :param columns: Columns requested by caller ("all", list, single str, or None).
    :param colmap: Mapping of available column names to SQLAlchemy column attributes.
    :return: Ordered, deduplicated list of column names including base columns.
    :raises ValueError: If any specified extra column name is not in colmap.
    """
    if columns in ("all", ["all"]):
        return list(colmap.keys())

    if columns is None or (isinstance(columns, list) and not columns):
        extras = list(DEFAULT_OVERVIEW_EXTRA_COLUMNS)
    elif isinstance(columns, str):
        extras = [columns]
    else:
        extras = list(columns)

    invalid = set(extras) - set(colmap.keys())
    if invalid:
        allowed = ", ".join(sorted(colmap.keys()))
        raise ValueError(
            f"Invalid column names: {', '.join(sorted(invalid))}. Allowed: {allowed}",
        )

    # Merge base + extras, de-duplicating while preserving order
    return list(dict.fromkeys((*DEFAULT_OVERVIEW_BASE_COLUMNS, *extras)))


def _build_overview_conditions(
    nta_nos: bool = False,
    schools: list[str] | None = None,
    academic_years: list[str] | str | None = None,
    active: bool = False,
) -> list[ColumnElement[bool]]:
    """Build SQLAlchemy where conditions for the clients overview query.

    :param nta_nos: Whether to filter for clients with Notenschutz or NTA.
    :param schools: Optional list of school names to filter by.
    :param academic_years: Academic year(s) to filter by, or "all" for no filter.
    :param active: Whether to filter only active cases.
    :return: List of SQLAlchemy binary expressions to apply as WHERE filters.
    """
    conditions: list[ColumnElement[bool]] = []
    if nta_nos:
        conditions.append(
            or_(
                clients_db.Client.notenschutz.is_(True),
                clients_db.Client.nachteilsausgleich.is_(True),
            ),
        )
    if schools:
        conditions.append(clients_db.Client.school.in_(schools))
    if academic_years and academic_years not in ("all", ["all"]):
        years = [academic_years] if isinstance(academic_years, str) else academic_years
        conditions.append(clients_db.Client.record_academic_year.in_(years))
    if active:
        conditions.append(clients_db.Client.case_active.is_(True))
    return conditions


class ClientsManager:
    def __init__(
        self,
        database_url: str,
    ) -> None:
        # set up logging for sqlalchemy
        logging.getLogger("sqlalchemy.engine").setLevel(config.core.logging)

        # connect to database
        logger.debug(f"trying to connect to database at {database_url}")
        self.database_url = database_url
        self.engine = create_engine(database_url, echo=False)
        self.Session = sessionmaker(bind=self.engine)

        # Cache mapper and column metadata
        self._mapper = inspect(clients_db.Client)
        self._colmap = {
            col.key: getattr(clients_db.Client, col.key) for col in self._mapper.columns
        }
        self._valid_keys = {c.key for c in self._mapper.column_attrs}

        logger.debug(f"created connection to database at {database_url}")

    def _get_client_or_raise(
        self,
        session: Session,
        client_id: int,
    ) -> clients_db.Client:
        """Retrieve a Client by ID from an active session or raise ClientNotFoundError.

        :param session: The active SQLAlchemy session.
        :param client_id: Primary key of the client to retrieve.
        :return: The loaded Client ORM instance.
        :raises ClientNotFoundError: If no client with the given client_id exists.
        """
        client = session.get(clients_db.Client, client_id)
        if client is None:
            raise ClientNotFoundError(client_id)
        return client

    def add_client(self, **client_data: Any) -> int:
        logger.debug("trying to add client")
        with self.Session() as session:
            with session.begin():
                new_client = clients_db.Client(**client_data)
                session.add(new_client)
            # Accessing client_id after commit (end of begin block)
            logger.info(f"added client: {new_client}")
            return new_client.client_id

    def get_decrypted_client(self, client_id: int) -> ClientRecord:
        logger.debug(f"trying to access client (client_id = {client_id})")
        with self.Session() as session:
            client = self._get_client_or_raise(session, client_id)
            return ClientRecord.model_validate(client)

    def get_client_view(self, client_id: int) -> ClientView:
        """Get a ClientView for the given client_id."""
        logger.debug(f"trying to access client view (client_id = {client_id})")
        with self.Session() as session:
            client = self._get_client_or_raise(session, client_id)
            return ClientView.model_validate(client)

    def get_clients_overview(
        self,
        nta_nos: bool = False,
        schools: list[str] | None = None,
        columns: list[str] | str | None = None,
        academic_years: list[str] | str | None = None,
        active: bool = False,
    ) -> list[dict[str, Any]]:
        logger.debug("trying to query client data for overview")

        final_columns = _resolve_overview_columns(columns, self._colmap)
        selected_cols = [self._colmap[name].label(name) for name in final_columns]
        stmt = select(*selected_cols)

        conditions = _build_overview_conditions(
            nta_nos=nta_nos,
            schools=schools,
            academic_years=academic_years,
            active=active,
        )
        if conditions:
            stmt = stmt.where(*conditions)

        with self.Session() as session:
            result = session.execute(
                stmt,
                execution_options={"yield_per": OVERVIEW_YIELD_PER},
            )
            return [dict(row) for row in result.mappings()]

    def copy_client(
        self,
        client_id: int,
        target_academic_year: str,
        reset_sessions: bool = True,
    ) -> int:
        """Copy a client record to a specified academic year.

        :param client_id: The ID of the client to copy.
        :param target_academic_year: The target academic year (e.g. '2026/27').
        :param reset_sessions: Whether to reset min_sessions and n_sessions to 0.
        :return: The client_id of the newly created client copy.
        """
        logger.debug(
            f"trying to copy client {client_id} "
            f"to academic year {target_academic_year}",
        )
        with self.Session() as session:
            with session.begin():
                client = self._get_client_or_raise(session, client_id)
                data: dict[str, Any] = {
                    k: getattr(client, k)
                    for k in _CLIENT_INIT_PARAMS
                    if hasattr(client, k)
                }
                data["record_academic_year"] = target_academic_year
                if reset_sessions:
                    data["min_sessions"] = 0
                    data["n_sessions"] = 0

                new_client = clients_db.Client(**data)
                session.add(new_client)

            logger.info(
                f"copied client {client_id} to {new_client.client_id} "
                f"for academic year {target_academic_year}",
            )
            return new_client.client_id

    def edit_client(self, client_ids: list[int], new_data: dict[str, Any]) -> None:
        """Batch update attributes across one or more client records.

        :param client_ids: List of client IDs to update.
        :param new_data: Dictionary mapping Client attribute names to new values.
        :raises ValueError: If new_data contains any unrecognized attribute keys.
        """
        logger.debug(f"editing clients (ids = {client_ids})")

        # Validate keys
        invalid_keys = set(new_data.keys()) - self._valid_keys
        if invalid_keys:
            raise ValueError(f"Invalid keys found: {', '.join(sorted(invalid_keys))}")

        with self.Session() as session, session.begin():
            stmt = select(clients_db.Client).where(
                clients_db.Client.client_id.in_(client_ids),
            )
            clients = session.scalars(stmt).all()

            found_ids = {client.client_id for client in clients}
            not_found_ids = set(client_ids) - found_ids

            if not_found_ids:
                logger.warning(
                    f"clients with following ids could not be found: {not_found_ids}",
                )

            for client in clients:
                for key, value in new_data.items():
                    logger.debug(
                        f"changing value for key: {key} for client: {client.client_id}",
                    )
                    setattr(client, key, value)

    def delete_client(self, client_id: int) -> None:
        logger.debug(f"deleting client {client_id}")
        with self.Session() as session, session.begin():
            client = self._get_client_or_raise(session, client_id)
            session.delete(client)

    def get_total_count(self) -> int:
        """Get the total number of clients in the database."""
        logger.debug("querying total client count from database")
        with self.Session() as session:
            count = session.scalar(select(func.count()).select_from(clients_db.Client))
            return count or 0

    def get_shredding_report(
        self,
        as_of: date | None = None,
        schools: list[str] | None = None,
    ) -> ShreddingReport:
        """Inspect database for clients due for shredding and unset shredding dates.

        :param as_of: Cutoff date to compare against (defaults to date.today()).
        :param schools: Optional filter for specific school names.
        :return: ShreddingReport containing due_clients and unset_clients.
        """
        cutoff = as_of or date.today()
        logger.debug(f"Querying shredding status as of {cutoff}")

        stmt = select(
            clients_db.Client.client_id,
            clients_db.Client.record_academic_year,
            clients_db.Client.school,
            clients_db.Client.class_name_encr,
            clients_db.Client.document_shredding_date_encr,
        )

        if schools:
            stmt = stmt.where(clients_db.Client.school.in_(schools))

        due_clients: list[ShreddingCandidateRecord] = []
        unset_clients: list[ShreddingUnsetRecord] = []

        with self.Session() as session:
            result = session.execute(
                stmt,
                execution_options={"yield_per": SHREDDING_YIELD_PER},
            )
            for row in result:
                shred_date = row.document_shredding_date_encr
                if shred_date is None:
                    unset_clients.append(
                        ShreddingUnsetRecord(
                            client_id=row.client_id,
                            record_academic_year=row.record_academic_year,
                            school=row.school,
                            class_name_encr=row.class_name_encr or "",
                        ),
                    )
                elif shred_date <= cutoff:
                    due_clients.append(
                        ShreddingCandidateRecord(
                            client_id=row.client_id,
                            record_academic_year=row.record_academic_year,
                            school=row.school,
                            document_shredding_date_encr=shred_date,
                        ),
                    )

        due_clients.sort(
            key=lambda c: (c.document_shredding_date_encr, c.school, c.client_id),
        )
        unset_clients.sort(key=lambda c: (c.school, c.client_id))

        return ShreddingReport(due_clients=due_clients, unset_clients=unset_clients)
