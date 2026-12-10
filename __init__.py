"""Service layer (business logic)."""
from ..core.database import DatabaseManager
from .category_service import CategoryService
from .inventory_service import InventoryService
from .report_service import DashboardService, TransactionService
from .stock_service import StockResult, StockService
from .supplier_service import SupplierService


class ServiceHub:
    """Creates every service around one shared DatabaseManager."""

    def __init__(self, db: DatabaseManager):
        self.db = db
        self.categories = CategoryService(db)
        self.suppliers = SupplierService(db)
        self.inventory = InventoryService(db)
        self.stock = StockService(db)
        self.dashboard = DashboardService(db)
        self.transactions = TransactionService(db)


__all__ = ["ServiceHub", "StockResult", "CategoryService", "SupplierService", "InventoryService",
           "StockService", "DashboardService", "TransactionService"]
