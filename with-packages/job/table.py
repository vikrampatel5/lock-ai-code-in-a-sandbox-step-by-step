"""Uses a package that was put in the image before the network was cut."""
from tabulate import tabulate

print(tabulate([["Monday", 40], ["Tuesday", 35]], headers=["day", "cups"]))
