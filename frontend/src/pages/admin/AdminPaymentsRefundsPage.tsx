import { useEffect, useState } from "react";
import { api, getApiErrorMessage } from "../../api/client";
import { useToast } from "../../hooks/useToast";
import { formatINR } from "../../utils/format";

interface PaymentRow {
  id: number;
  booking_code: string;
  customer_email: string;
  method: string;
  amount: string;
  status: string;
  gateway_ref: string;
  masked_instrument: string;
}

interface RefundRow {
  id: number;
  refund_ref: string;
  booking_code: string;
  customer_email: string;
  amount: string;
  reason: string;
  status: string;
}

export function AdminPaymentsRefundsPage() {
  const { showToast } = useToast();
  const [payments, setPayments] = useState<PaymentRow[]>([]);
  const [refunds, setRefunds] = useState<RefundRow[]>([]);

  const load = () => {
    Promise.all([
      api.get<{ results: PaymentRow[] }>("/payments/admin/transactions/"),
      api.get<{ results: RefundRow[] }>("/payments/admin/refunds/"),
    ]).then(([pRes, rRes]) => {
      setPayments(pRes.data.results || []);
      setRefunds(rRes.data.results || []);
    });
  };

  useEffect(() => {
    load();
  }, []);

  const handleRefundAction = async (id: number, action: "APPROVE" | "REJECT") => {
    try {
      await api.post(`/payments/admin/refunds/${id}/action/`, { action });
      showToast(`Refund ${action.toLowerCase()}ed.`, "success");
      load();
    } catch (err) {
      showToast(getApiErrorMessage(err), "error");
    }
  };

  return (
    <div className="space-y-8">
      <div>
        <h1 className="font-display text-2xl font-extrabold text-white">Simulated Payments & Refunds</h1>
        <p className="text-sm text-zinc-400">Audit payment gateway transactions and approve or reject cancellation refunds</p>
      </div>

      {/* Refund Queue */}
      <div className="rounded-2xl border border-white/10 bg-[#14141C] p-5">
        <h2 className="mb-4 font-display text-base font-bold text-white">Refund Requests</h2>
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead>
              <tr className="border-b border-white/10 text-zinc-400">
                <th className="py-2">Refund Ref</th>
                <th className="py-2">Booking</th>
                <th className="py-2">Customer</th>
                <th className="py-2">Amount</th>
                <th className="py-2">Status</th>
                <th className="py-2 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-white/5">
              {refunds.map((r) => (
                <tr key={r.id}>
                  <td className="py-3 font-mono font-bold text-white">{r.refund_ref}</td>
                  <td className="py-3 text-zinc-300">{r.booking_code}</td>
                  <td className="py-3 text-zinc-300">{r.customer_email}</td>
                  <td className="py-3 font-bold text-white">{formatINR(r.amount)}</td>
                  <td className="py-3">{r.status}</td>
                  <td className="py-3 text-right space-x-2">
                    {r.status === "PENDING" && (
                      <>
                        <button
                          type="button"
                          onClick={() => handleRefundAction(r.id, "APPROVE")}
                          className="rounded-lg bg-emerald-600 px-2.5 py-1 text-[11px] font-bold text-white"
                        >
                          Approve
                        </button>
                        <button
                          type="button"
                          onClick={() => handleRefundAction(r.id, "REJECT")}
                          className="rounded-lg bg-red-600/80 px-2.5 py-1 text-[11px] font-bold text-white"
                        >
                          Reject
                        </button>
                      </>
                    )}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Transactions */}
      <div className="overflow-x-auto rounded-2xl border border-white/10 bg-[#14141C]">
        <table className="w-full text-left text-xs">
          <thead>
            <tr className="border-b border-white/10 text-zinc-400">
              <th className="p-4">Gateway Ref</th>
              <th className="p-4">Booking</th>
              <th className="p-4">Method</th>
              <th className="p-4">Amount</th>
              <th className="p-4">Status</th>
            </tr>
          </thead>
          <tbody className="divide-y divide-white/5">
            {payments.map((p) => (
              <tr key={p.id}>
                <td className="p-4 font-mono font-bold text-white">{p.gateway_ref}</td>
                <td className="p-4 text-zinc-300">{p.booking_code}</td>
                <td className="p-4 text-zinc-300">
                  {p.method} ({p.masked_instrument})
                </td>
                <td className="p-4 font-bold text-white">{formatINR(p.amount)}</td>
                <td className="p-4">
                  <span
                    className={`rounded-full px-2.5 py-0.5 text-[10px] font-bold ${
                      p.status === "SUCCESS"
                        ? "bg-emerald-500/15 text-emerald-400"
                        : p.status === "REFUNDED"
                        ? "bg-sky-500/15 text-sky-400"
                        : "bg-red-500/15 text-red-400"
                    }`}
                  >
                    {p.status}
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
