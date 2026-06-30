#include "order_book.hpp"

#include <iomanip>
#include <iostream>
#include <regex>
#include <sstream>
#include <stdexcept>

using namespace marketlab;

static std::string str(const std::string& json, const std::string& key, bool required = true) {
  std::regex r("\\\"" + key + "\\\"\\s*:\\s*\\\"([^\\\"]*)\\\"");
  std::smatch m;
  if (std::regex_search(json, m, r)) return m[1];
  if (required) throw std::invalid_argument("missing string field: " + key);
  return "";
}
static double number(const std::string& json, const std::string& key, double fallback = 0) {
  std::regex r("\\\"" + key + "\\\"\\s*:\\s*(-?[0-9]+(?:\\.[0-9]+)?)");
  std::smatch m;
  return std::regex_search(json, m, r) ? std::stod(m[1]) : fallback;
}
static std::string esc(const std::string& s) {
  std::string out; for (char c : s) { if (c == '"' || c == '\\') out += '\\'; out += c; } return out;
}
static void snapshot(const OrderBook& book) {
  auto levels = [](const std::vector<Level>& xs) {
    std::ostringstream o; o << '[';
    for (size_t i = 0; i < xs.size(); ++i) { if (i) o << ','; o << "[" << xs[i].price << ',' << xs[i].quantity << "]"; }
    return o.str() + ']';
  };
  std::cout << "{\"type\":\"book\",\"bids\":" << levels(book.bids())
            << ",\"asks\":" << levels(book.asks()) << "}" << std::endl;
}

int main() {
  std::cout << std::setprecision(12);
  OrderBook book;
  std::string line;
  while (std::getline(std::cin, line)) {
    try {
      const auto type = str(line, "type");
      if (type == "submit") {
        Order o{str(line, "order_id"), str(line, "agent_id"),
                str(line, "side") == "buy" ? Side::Buy : Side::Sell,
                str(line, "order_type") == "market" ? OrderType::Market : OrderType::Limit,
                number(line, "price"), static_cast<int>(number(line, "quantity"))};
        auto result = book.submit(o);
        std::cout << "{\"type\":\"accepted\",\"order_id\":\"" << esc(o.id)
                  << "\",\"rested\":" << (result.rested ? "true" : "false")
                  << ",\"remaining\":" << result.remaining << "}" << std::endl;
        for (const auto& t : result.trades)
          std::cout << "{\"type\":\"trade\",\"maker_order_id\":\"" << esc(t.maker_order_id)
                    << "\",\"taker_order_id\":\"" << esc(t.taker_order_id)
                    << "\",\"maker_agent_id\":\"" << esc(t.maker_agent_id)
                    << "\",\"taker_agent_id\":\"" << esc(t.taker_agent_id)
                    << "\",\"price\":" << t.price << ",\"quantity\":" << t.quantity << "}" << std::endl;
        snapshot(book);
      } else if (type == "cancel") {
        auto id = str(line, "order_id");
        std::cout << "{\"type\":\"cancelled\",\"order_id\":\"" << esc(id)
                  << "\",\"found\":" << (book.cancel(id) ? "true" : "false") << "}" << std::endl;
        snapshot(book);
      } else if (type == "snapshot") snapshot(book);
      else throw std::invalid_argument("unknown message type");
    } catch (const std::exception& e) {
      std::cout << "{\"type\":\"error\",\"message\":\"" << esc(e.what()) << "\"}" << std::endl;
    }
  }
}
