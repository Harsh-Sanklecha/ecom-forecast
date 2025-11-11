# app/kg_builder.py
from typing import List, Dict, Any
import pandas as pd
import networkx as nx
import uuid
from datetime import datetime

def make_node(node_id: str, label: str, type_: str, description: str, metadata: dict):
    return {
        "id": node_id,
        "label": label,
        "type": type_,
        "description": description,
        "metadata": metadata
    }

class RevenueKG:
    def __init__(self):
        self.G = nx.DiGraph()
        self.created_on = datetime.utcnow().isoformat()

    def add_node(self, node):
        nid = node["id"]
        node.setdefault("metadata", {})
        node["metadata"].setdefault("created_on", self.created_on)
        self.G.add_node(nid, **node)

    def add_edge(self, src, dst, relation="related", metadata=None):
        self.G.add_edge(src, dst, relation=relation, metadata=metadata or {})

    def nodes(self):
        return [self.G.nodes[n] for n in self.G.nodes]

    def edges(self):
        return [{"from":u,"to":v, **self.G.edges[u,v]} for u,v in self.G.edges]

    def to_serializable(self):
        return {
            "nodes": [self.G.nodes[n] for n in self.G.nodes],
            "edges": [{"from":u,"to":v,"relation":self.G.edges[u,v].get("relation"), "metadata":self.G.edges[u,v].get("metadata",{})} for u,v in self.G.edges]
        }

def build_from_revenue_sheet(path: str, sheet_name: str="Revenue Build up"):
    df = pd.read_excel(path, sheet_name=sheet_name)
    # This function is intentionally generic — map your exact columns to KG nodes
    kg = RevenueKG()
    # Example canonical nodes:
    nodes = [
        ("MarketingExpense", "Marketing Expense", "driver", "Total marketing spend per period"),
        ("CAC", "Customer Acquisition Cost", "metric", "MarketingExpense / NewCustomers"),
        ("NewCustomers", "New Customers", "metric", "New customers acquired in period"),
        ("TotalCustomers", "Total Customers", "metric", "Cumulative active customers"),
        ("AverageOrder", "Average Orders per Customer", "metric", "Average orders per customer per month"),
        ("AOV", "Average Order Value", "metric", "Average basket value"),
        ("GMV", "GMV", "output", "Gross Merchandise Value = TotalCustomers * AverageOrder * AOV")
    ]
    for nid,label,type_,desc in nodes:
        meta = {"unit": "currency" if nid not in ["NewCustomers","TotalCustomers","AverageOrder"] else ("count" if "Customers" in nid else "orders/customer"),
                "frequency":"monthly", "source": path}
        kg.add_node(make_node(nid, label, type_, desc, meta))

    # Add edges
    kg.add_edge("MarketingExpense","CAC", relation="determines")
    kg.add_edge("MarketingExpense","NewCustomers", relation="drives_via_conversion")
    kg.add_edge("NewCustomers","TotalCustomers", relation="adds_to")
    kg.add_edge("TotalCustomers","GMV", relation="multiplies_with")
    kg.add_edge("AverageOrder","GMV", relation="multiplies_with")
    kg.add_edge("AOV","GMV", relation="multiplies_with")

    # Optionally extract example values from the sheet and attach to metadata
    # e.g., find baseline marketing spend column or columns that contain 'Marketing' in header
    for col in df.columns:
        c = str(col).lower()
        if "marketing" in c:
            # attach a small sample to MarketingExpense metadata
            try:
                sample = df[col].dropna().head(5).tolist()
            except Exception:
                sample = []
            node = kg.G.nodes["MarketingExpense"]
            node["metadata"]["example_values"] = sample

    return kg
