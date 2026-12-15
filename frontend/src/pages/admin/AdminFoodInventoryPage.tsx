import { useEffect, useState } from "react";
import { Plus, UtensilsCrossed } from "lucide-react";
import { api, getApiErrorMessage } from "../../api/client";
import { useToast } from "../../hooks/useToast";
import type { FoodItem } from "../../types";
import { formatINR } from "../../utils/format";

interface FoodOrderRow {
  id: number;
  order_code: string;
  theatre_name: string;
  total_amount: string;
  status: string;
}

export function AdminFoodInventoryPage() {
  const { showToast } = useToast();
  const [items, setItems] = useState<FoodItem[]>([]);
  const [orders, setOrders] = useState<FoodOrderRow[]>([]);

  const load = () => {
    Promise.all([
      api.get<{ results: FoodItem[] }>("/food/admin/items/"),
      api.get<{ results: FoodOrderRow[] }>("/food/admin/orders/"),
    ]).then(([iRes, oRes]) => {
      setItems(iRes.data.results || []);
      setOrders(oRes.data.results || []);
    });
  };

  useEffect(() => {
    load();
  }, []);

  const handleRestock = async (item: FoodItem, qty: number) => {
    try {
      await api.post(`/food/admin/items/${item.id}/adjust-stock/`, {
        delta_qty: qty,
        movement_type: "RESTOCK",
        note: "Quick admin restock",
      });
      showToast(`Added +${qty} units to ${item.name}`, "success");
      load();
    } catch (err) {
      showToast(getApiErrorMessage(err), "error");
    }
  };

  const handleOrderStatus = async (orderId: number, statusVal: string) => {
    try {
      await api.patch(`/food/admin/orders/${orderId}/status/`, { status: statusVal });
      showToast(`Order status updated to ${statusVal}`, "info");
      load();
    } catch (err) {
      showToast(getApiErrorMessage(err), "error");
    }
  };

  return (
    <div className="space-y-8">
      <div>
        <h1 className="font-display text-2xl font-extrabold text-white">Food Catalogue & Inventory</h1>
        <p className="text-sm text-zinc-400">Theatre-wise F&B stock tracking, restock adjustments, and order fulfillment</p>
      </div>

      <div className="overflow-x-auto rounded-2xl border border-white/10 bg-[#14141C]">
        <table className="w-full text-left text-xs">
          <thead>
            <tr className="border-b border-white/10 text-zinc-400">
              <th className="p-4">Item</th>
              <th className="p-4">Theatre</th>
              <th className="p-4">Category</th>
              <th className="p-4">Price</th>
              <th className="p-4">Stock</th>
              <th className="p-4 text-right">Restock</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-white/5">
            {items.slice(0, 25).map((item) => (
              <tr key={item.id}>
                <td className="p-4 font-bold text-white">{item.name}</td>
                <td className="p-4 text-zinc-300">{item.theatre_name}</td>
                <td className="p-4 text-zinc-400">{item.category_name}</td>
                <td className="p-4 font-semibold text-white">{formatINR(item.price)}</td>
                <td className="p-4">
                  <span
                    className={`rounded-full px-2.5 py-0.5 text-[10px] font-bold ${
                      item.is_low_stock
                        ? "bg-red-500/15 text-red-400"
                        : "bg-emerald-500/15 text-emerald-400"
                    }`}
                  >
                    {item.stock_qty} units
                  </span>
                </td>
                <td className="p-4 text-right">
                  <button
                    type="button"
                    onClick={() => handleRestock(item, 20)}
                    className="inline-flex items-center gap-1 rounded-lg border border-white/15 px-2.5 py-1 text-[11px] font-semibold text-zinc-200 hover:border-[#E50914]"
                  >
                    <Plus className="h-3 w-3" /> +20 Stock
                  </button>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="rounded-2xl border border-white/10 bg-[#14141C] p-5">
        <h2 className="mb-4 flex items-center gap-2 font-display text-base font-bold text-white">
          <UtensilsCrossed className="h-4 w-4 text-[#E50914]" /> Recent F&B Orders
        </h2>
        <div className="space-y-2">
          {orders.slice(0, 15).map((o) => (
            <div key={o.id} className="flex flex-wrap items-center justify-between gap-2 rounded-xl bg-[#0A0A0F] p-3 text-xs">
              <div>
                <span className="font-mono font-bold text-white">{o.order_code}</span>
                <span className="ml-3 text-zinc-400">{o.theatre_name}</span>
              </div>
              <div className="flex items-center gap-3">
                <span className="font-bold text-white">{formatINR(o.total_amount)}</span>
                <select
                  value={o.status}
                  onChange={(e) => handleOrderStatus(o.id, e.target.value)}
                  className="rounded-lg border border-white/10 bg-[#14141C] px-2.5 py-1 text-xs text-white"
                >
                  {["PENDING", "CONFIRMED", "PREPARING", "READY", "DELIVERED", "CANCELLED"].map((st) => (
                    <option key={st} value={st}>
                      {st}
                    </option>
                  ))}
                </select>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
