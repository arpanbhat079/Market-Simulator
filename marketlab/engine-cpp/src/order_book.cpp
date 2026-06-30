#include "order_book.hpp"

#include <algorithm>
#include <stdexcept>

namespace marketlab {

SubmitResult OrderBook::submit(Order incoming) {
  if (incoming.id.empty() || incoming.agent_id.empty() || incoming.quantity <= 0)
    throw std::invalid_argument("order id, agent id, and positive quantity are required");
  if (index_.count(incoming.id)) throw std::invalid_argument("duplicate order id");
  if (incoming.type == OrderType::Limit && incoming.price <= 0)
    throw std::invalid_argument("limit price must be positive");

  incoming.sequence = next_sequence_++;
  SubmitResult result{{}, false, incoming.quantity};

  auto crosses = [&](double resting_price) {
    if (incoming.type == OrderType::Market) return true;
    return incoming.side == Side::Buy ? incoming.price >= resting_price
                                      : incoming.price <= resting_price;
  };

  if (incoming.side == Side::Buy) {
    while (incoming.quantity > 0 && !asks_.empty() && crosses(asks_.begin()->first)) {
      auto level = asks_.begin();
      auto& queue = level->second;
      Order& maker = queue.front();
      int fill = std::min(incoming.quantity, maker.quantity);
      result.trades.push_back({maker.id, incoming.id, maker.agent_id, incoming.agent_id,
                               maker.price, fill});
      incoming.quantity -= fill;
      maker.quantity -= fill;
      if (maker.quantity == 0) { index_.erase(maker.id); queue.pop_front(); }
      if (queue.empty()) asks_.erase(level);
    }
    if (incoming.quantity > 0 && incoming.type == OrderType::Limit) {
      bids_[incoming.price].push_back(incoming);
      index_[incoming.id] = {incoming.side, incoming.price};
      result.rested = true;
    }
  } else {
    while (incoming.quantity > 0 && !bids_.empty() && crosses(bids_.begin()->first)) {
      auto level = bids_.begin();
      auto& queue = level->second;
      Order& maker = queue.front();
      int fill = std::min(incoming.quantity, maker.quantity);
      result.trades.push_back({maker.id, incoming.id, maker.agent_id, incoming.agent_id,
                               maker.price, fill});
      incoming.quantity -= fill;
      maker.quantity -= fill;
      if (maker.quantity == 0) { index_.erase(maker.id); queue.pop_front(); }
      if (queue.empty()) bids_.erase(level);
    }
    if (incoming.quantity > 0 && incoming.type == OrderType::Limit) {
      asks_[incoming.price].push_back(incoming);
      index_[incoming.id] = {incoming.side, incoming.price};
      result.rested = true;
    }
  }
  result.remaining = incoming.quantity;
  return result;
}

bool OrderBook::cancel(const std::string& id) {
  auto found = index_.find(id);
  if (found == index_.end()) return false;
  const auto [side, price] = found->second;
  auto remove = [&](auto& levels) {
    auto level = levels.find(price);
    if (level == levels.end()) return false;
    auto& q = level->second;
    auto it = std::find_if(q.begin(), q.end(), [&](const Order& o) { return o.id == id; });
    if (it == q.end()) return false;
    q.erase(it);
    if (q.empty()) levels.erase(level);
    return true;
  };
  bool removed = side == Side::Buy ? remove(bids_) : remove(asks_);
  if (removed) index_.erase(found);
  return removed;
}

std::vector<Level> OrderBook::bids(std::size_t depth) const {
  std::vector<Level> out;
  for (const auto& [price, q] : bids_) {
    int total = 0; for (const auto& o : q) total += o.quantity;
    out.push_back({price, total}); if (out.size() == depth) break;
  }
  return out;
}

std::vector<Level> OrderBook::asks(std::size_t depth) const {
  std::vector<Level> out;
  for (const auto& [price, q] : asks_) {
    int total = 0; for (const auto& o : q) total += o.quantity;
    out.push_back({price, total}); if (out.size() == depth) break;
  }
  return out;
}

}  // namespace marketlab
