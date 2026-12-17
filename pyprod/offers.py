"""Carry a Monday supplier CSV from the external drop to the approval host."""
from intersystems_pyprod import Production, ServiceItem, OperationItem

iris_package_name = "SheetsFeed"


class Offers(Production):
    description = "Monday capacity offers for SCO Sheets"
    services = [
        ServiceItem(
            "SupplierDrop", "EnsLib.File.PassthroughService",
            host_settings={"TargetConfigNames": "ApprovalInbox"},
            adapter_settings={"FilePath": "/tmp/sheets-feed/drop/", "FileSpec": "*.csv",
                              "CallInterval": 1, "DeleteFromServer": 1},
        )
    ]
    operations = [
        OperationItem(
            "ApprovalInbox", "EnsLib.File.PassthroughOperation",
            adapter_settings={"FilePath": "/tmp/sheets-feed/inbox/"},
        )
    ]
