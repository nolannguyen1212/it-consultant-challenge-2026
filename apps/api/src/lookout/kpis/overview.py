from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Final

from lookout.actions.tasks import Task
from lookout.kpis.report import Ratio, is_due, is_on_time_and_complete
from lookout.orders.timeline import OrderView
from lookout.risk.flag import Flag
from lookout.shared.market import Store, stores_in
from lookout.shared.model import Country

LATEST_ALERTS: Final = 10
NEXT_AT_RISK: Final = 3


@dataclass(frozen=True)
class StoreOverview:
    store: Store
    open_tasks: int
    at_risk_orders: int
    on_time_complete: Ratio
    next_at_risk: tuple[tuple[OrderView, tuple[Flag, ...]], ...]


@dataclass(frozen=True)
class Overview:
    country: Country
    stores: tuple[StoreOverview, ...]
    latest_alerts: tuple[Flag, ...]


def build_overview(
    country: Country,
    views: Sequence[OrderView],
    flags_by_order: Mapping[str, Sequence[Flag]],
    tasks: Mapping[str, Task],
) -> Overview:
    flags = [flag for view in views for flag in flags_by_order.get(view.order.order_id, [])]
    latest = sorted(flags, key=lambda flag: (flag.detected_at, flag.flag_id), reverse=True)[:LATEST_ALERTS]
    return Overview(
        country=country,
        stores=tuple(store_overview(store, views, flags_by_order, tasks) for store in stores_in(country)),
        latest_alerts=tuple(latest),
    )


def store_overview(
    store: Store, views: Sequence[OrderView], flags_by_order: Mapping[str, Sequence[Flag]], tasks: Mapping[str, Task]
) -> StoreOverview:
    store_views = [view for view in views if view.order.store_id == store.store_id]
    at_risk = [view for view in store_views if any(flag.active for flag in flags_by_order.get(view.order.order_id, []))]
    due = [view for view in store_views if is_due(view)]
    open_tasks = sum(
        1 for view in store_views if (task := tasks.get(view.order.order_id)) is not None and task.status == "open"
    )
    return StoreOverview(
        store=store,
        open_tasks=open_tasks,
        at_risk_orders=len(at_risk),
        on_time_complete=Ratio(sum(map(is_on_time_and_complete, due)), len(due)),
        next_at_risk=tuple(
            (view, tuple(flags_by_order.get(view.order.order_id, [])))
            for view in sorted(at_risk, key=lambda view: view.order.promised_date)[:NEXT_AT_RISK]
        ),
    )
