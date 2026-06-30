#pragma once

#include <cstdint>
#include <deque>
#include <map>
#include <optional>
#include <string>
#include <unordered_map>
#include <vector>

namespace marketlab {

enum class Side { Buy, Sell };
enum class OrderType { Limit, Market };

struct Order {
  std::string id;
  std::string agent_id;
  Side side;
  OrderType type;
  double price;
  int quantity;
  std::uint64_t sequence = 0;
};

struct Trade {
  std::string maker_order_id;
  std::string taker_order_id;
  std::string maker_agent_id;
  std::string taker_agent_id;
  double price;
  int quantity;
};

struct Level { double price; int quantity; };
struct SubmitResult { std::vector<Trade> trades; bool rested; int remaining; };

class OrderBook {
 public:
  SubmitResult submit(Order order);
  bool cancel(const std::string& order_id);
  std::vector<Level> bids(std::size_t depth = 10) const;
  std::vector<Level> asks(std::size_t depth = 10) const;

 private:
  using Queue = std::deque<Order>;
  std::map<double, Queue, std::greater<double>> bids_;
  std::map<double, Queue> asks_;
  std::unordered_map<std::string, std::pair<Side, double>> index_;
  std::uint64_t next_sequence_ = 1;
};

}  // namespace marketlab
