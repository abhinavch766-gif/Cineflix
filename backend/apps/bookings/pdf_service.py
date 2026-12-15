from io import BytesIO

import qrcode
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.units import mm
from reportlab.lib.utils import ImageReader
from reportlab.pdfgen import canvas


def generate_qr_png_bytes(data: str) -> bytes:
    """Render QR code payload string as PNG bytes."""
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_M,
        box_size=8,
        border=2,
    )
    qr.add_data(data)
    qr.make(fit=True)
    img = qr.make_image(fill_color="#111827", back_color="white")
    buf = BytesIO()
    img.save(buf, format="PNG")
    return buf.getvalue()


def generate_booking_pdf(booking) -> bytes:
    """Generate a cinematic CINEFLIX E-Ticket & Tax Invoice PDF."""
    buf = BytesIO()
    p = canvas.Canvas(buf, pagesize=A4)
    width, height = A4

    # Header banner
    p.setFillColor(colors.HexColor("#0A0A0F"))
    p.rect(0, height - 95, width, 95, stroke=0, fill=1)
    p.setFillColor(colors.HexColor("#E50914"))
    p.rect(0, height - 99, width, 4, stroke=0, fill=1)

    p.setFillColor(colors.white)
    p.setFont("Helvetica-Bold", 24)
    p.drawString(24 * mm, height - 48, "CINEFLIX")
    p.setFont("Helvetica", 10)
    p.setFillColor(colors.HexColor("#D1D5DB"))
    p.drawString(24 * mm, height - 66, "OFFICIAL E-TICKET & TAX INVOICE")

    p.setFont("Helvetica-Bold", 12)
    p.setFillColor(colors.white)
    p.drawRightString(width - 24 * mm, height - 48, f"Booking ID: {booking.booking_code}")
    p.setFont("Helvetica", 10)
    p.setFillColor(colors.HexColor("#10B981"))
    p.drawRightString(width - 24 * mm, height - 66, f"STATUS: {booking.status}")

    # Movie & Show Info Card
    y = height - 135
    p.setFillColor(colors.HexColor("#111827"))
    p.setFont("Helvetica-Bold", 18)
    p.drawString(24 * mm, y, booking.show.movie.title)

    y -= 18
    p.setFont("Helvetica", 10.5)
    p.setFillColor(colors.HexColor("#4B5563"))
    p.drawString(
        24 * mm,
        y,
        f"{booking.show.language} • {booking.show.format} • {booking.show.movie.certification} • {booking.show.movie.runtime_mins} mins",
    )

    y -= 24
    p.setFillColor(colors.HexColor("#1F2937"))
    p.setFont("Helvetica-Bold", 11)
    p.drawString(24 * mm, y, f"Theatre: {booking.show.screen.theatre.name} ({booking.show.screen.theatre.city.name})")
    y -= 16
    p.setFont("Helvetica", 10)
    p.drawString(24 * mm, y, f"Screen: {booking.show.screen.name} ({booking.show.screen.screen_type})")
    y -= 16
    from django.utils import timezone

    local_start = timezone.localtime(booking.show.start_time)
    p.drawString(24 * mm, y, f"Showtime: {local_start.strftime('%a, %d %b %Y • %I:%M %p')}")
    y -= 16
    p.drawString(24 * mm, y, f"Customer: {booking.user.full_name} ({booking.user.email})")

    # Seats Box
    seats = [
        f"{bs.seat.row_label}{bs.seat.seat_number} ({bs.seat.category.display_name})"
        for bs in booking.booking_seats.select_related("seat", "seat__category").all()
    ]
    y -= 26
    p.setFillColor(colors.HexColor("#F3F4F6"))
    p.roundRect(24 * mm, y - 16, width - 95 * mm, 32, 4, stroke=0, fill=1)
    p.setFillColor(colors.HexColor("#111827"))
    p.setFont("Helvetica-Bold", 10.5)
    p.drawString(28 * mm, y, f"Seats ({len(seats)}): {', '.join(seats[:6])}")
    if len(seats) > 6:
        p.drawString(28 * mm, y - 12, ", ".join(seats[6:]))

    # Embed QR Code on right
    qr_content = booking.qr_payload or f'{{"booking_code":"{booking.booking_code}"}}'
    qr_img = ImageReader(BytesIO(generate_qr_png_bytes(qr_content)))
    p.drawImage(qr_img, width - 64 * mm, height - 245, width=40 * mm, height=40 * mm)
    p.setFont("Helvetica", 8)
    p.setFillColor(colors.HexColor("#6B7280"))
    p.drawCentredString(width - 44 * mm, height - 255, "Scan at Theatre Gate")

    # Divider
    y -= 44
    p.setStrokeColor(colors.HexColor("#E5E7EB"))
    p.line(24 * mm, y, width - 24 * mm, y)

    # Price Breakdown
    y -= 24
    p.setFont("Helvetica-Bold", 12)
    p.setFillColor(colors.HexColor("#111827"))
    p.drawString(24 * mm, y, "Payment & Invoice Summary")

    rows = [
        ("Ticket Subtotal", f"INR {booking.ticket_subtotal:.2f}"),
        ("Food & Beverage", f"INR {booking.food_subtotal:.2f}"),
        ("Convenience Fee", f"INR {booking.convenience_fee:.2f}"),
        ("GST / Taxes (18%)", f"INR {booking.tax_amount:.2f}"),
    ]
    if booking.discount_amount > 0:
        rows.append(("Discount", f"- INR {booking.discount_amount:.2f}"))

    p.setFont("Helvetica", 10.5)
    for label, val in rows:
        y -= 18
        p.setFillColor(colors.HexColor("#4B5563"))
        p.drawString(24 * mm, y, label)
        p.drawRightString(width - 24 * mm, y, val)

    y -= 12
    p.line(24 * mm, y, width - 24 * mm, y)
    y -= 20
    p.setFont("Helvetica-Bold", 13)
    p.setFillColor(colors.HexColor("#E50914"))
    p.drawString(24 * mm, y, "Total Paid")
    p.drawRightString(width - 24 * mm, y, f"INR {booking.total_amount:.2f}")

    # Food items if present
    food_orders = list(booking.food_orders.prefetch_related("items__food_item").all())
    if food_orders:
        y -= 32
        p.setFont("Helvetica-Bold", 11)
        p.setFillColor(colors.HexColor("#111827"))
        p.drawString(24 * mm, y, "Food & Beverage Order")
        p.setFont("Helvetica", 10)
        p.setFillColor(colors.HexColor("#4B5563"))
        for fo in food_orders:
            for item in fo.items.all():
                y -= 16
                p.drawString(
                    24 * mm,
                    y,
                    f"{item.quantity}x {item.food_item.name} ({fo.order_code})",
                )
                p.drawRightString(
                    width - 24 * mm,
                    y,
                    f"INR {item.unit_price * item.quantity:.2f}",
                )

    # Footer Signature
    p.setFont("Helvetica", 8)
    p.setFillColor(colors.HexColor("#9CA3AF"))
    sig_preview = (booking.qr_signature or "")[:32]
    p.drawString(
        24 * mm,
        24 * mm,
        f"HMAC Verification Digest: {sig_preview}... • Generated by CINEFLIX Booking Engine",
    )

    p.showPage()
    p.save()
    return buf.getvalue()
