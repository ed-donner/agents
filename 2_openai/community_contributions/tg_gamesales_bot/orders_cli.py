"""A small tool for the shop manager to view orders and update their status.

Examples:
  python orders_cli.py list              show all orders
  python orders_cli.py list pending      show only pending orders
  python orders_cli.py paid ORD-1001     mark an order as paid
  python orders_cli.py delivered ORD-1001
  python orders_cli.py cancelled ORD-1001
  python orders_cli.py pending ORD-1001  put it back to pending
"""
import sys

import storage

USAGE = __doc__


def show(order: dict) -> None:
    who = f"@{order['username']}" if order["username"] else "no username"
    when = order["created_at"].replace("T", " ")[:16]
    print(f"{order['id']} | {order['status']:<9} | {when} UTC | ${order['total']:.2f}")
    print(f"    Customer: {order['customer_name']} ({who}), chat id {order['chat_id']}")
    print(f"    Items:    {order['items']}")
    if not order.get("manager_notified"):
        print("    !! The manager was NOT alerted by Pushover for this order. Contact the buyer.")
    print()


def main() -> None:
    args = sys.argv[1:]

    if not args:
        print(USAGE)
        return

    command = args[0].lower()

    if command == "list":
        status = args[1].lower() if len(args) > 1 else None
        if status and status not in storage.STATUSES:
            print(f"Status must be one of: {', '.join(storage.STATUSES)}")
            return
        orders = storage.list_orders(status)
        if not orders:
            print("No orders found.")
        for order in orders:
            show(order)

    elif command in storage.STATUSES and len(args) == 2:
        order = storage.set_status(args[1], command)
        if order is None:
            print(f"Order {args[1]} not found. Run 'list' to see order IDs.")
        else:
            print(f"{order['id']} is now: {order['status']}")

    else:
        print(USAGE)


if __name__ == "__main__":
    main()
