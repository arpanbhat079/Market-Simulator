#include "order_book.hpp"
#include <cassert>
#include <iostream>
using namespace marketlab;

static Order limit(std::string id, std::string agent, Side side, double px, int qty) {
  return {id, agent, side, OrderType::Limit, px, qty};
}
int main() {
  OrderBook b;
  b.submit(limit("s1", "a", Side::Sell, 101, 5));
  b.submit(limit("s2", "b", Side::Sell, 101, 5));
  auto r = b.submit({"m1", "c", Side::Buy, OrderType::Market, 0, 7});
  assert(r.trades.size() == 2);
  assert(r.trades[0].maker_order_id == "s1" && r.trades[0].quantity == 5);
  assert(r.trades[1].maker_order_id == "s2" && r.trades[1].quantity == 2);
  assert(b.asks()[0].quantity == 3);
  b.submit(limit("b1", "a", Side::Buy, 99, 4));
  assert(b.cancel("b1")); assert(!b.cancel("missing"));
  auto cross = b.submit(limit("b2", "d", Side::Buy, 102, 3));
  assert(cross.trades.size() == 1 && b.asks().empty());
  std::cout << "matching engine tests passed\n";
}
