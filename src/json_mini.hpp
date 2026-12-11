#pragma once
#include <cctype>
#include <cmath>
#include <iomanip>
#include <map>
#include <sstream>
#include <stdexcept>
#include <string>
#include <vector>

namespace json_mini {

enum class Type { Null, Bool, Number, String, Array, Object };

struct Value {
  Type type = Type::Null;
  bool bool_val = false;
  double num_val = 0.0;
  std::string str_val;
  std::vector<Value> arr_val;
  std::map<std::string, Value> obj_val;

  static Value make_null() { return Value{}; }
  static Value make_bool(bool b) {
    Value v;
    v.type = Type::Bool;
    v.bool_val = b;
    return v;
  }
  static Value make_num(double n) {
    Value v;
    v.type = Type::Number;
    v.num_val = n;
    return v;
  }
  static Value make_str(std::string s) {
    Value v;
    v.type = Type::String;
    v.str_val = std::move(s);
    return v;
  }
  static Value make_arr() {
    Value v;
    v.type = Type::Array;
    return v;
  }
  static Value make_obj() {
    Value v;
    v.type = Type::Object;
    return v;
  }

  bool is_null() const { return type == Type::Null; }
  bool is_bool() const { return type == Type::Bool; }
  bool is_num() const { return type == Type::Number; }
  bool is_str() const { return type == Type::String; }
  bool is_arr() const { return type == Type::Array; }
  bool is_obj() const { return type == Type::Object; }

  bool has(const std::string& k) const {
    return type == Type::Object && obj_val.find(k) != obj_val.end();
  }

  const Value& get(const std::string& k) const {
    static const Value null_v;
    if (type != Type::Object) return null_v;
    auto it = obj_val.find(k);
    return it == obj_val.end() ? null_v : it->second;
  }

  std::string as_str(const std::string& def = "") const {
    return type == Type::String ? str_val : def;
  }
  double as_num(double def = 0.0) const {
    return type == Type::Number ? num_val : def;
  }
  long long as_int(long long def = 0) const {
    return type == Type::Number ? static_cast<long long>(std::llround(num_val)) : def;
  }
  bool as_bool(bool def = false) const {
    return type == Type::Bool ? bool_val : def;
  }
};

inline std::string escape_str(const std::string& s) {
  std::ostringstream out;
  out << '"';
  for (unsigned char c : s) {
    switch (c) {
      case '"': out << "\\\""; break;
      case '\\': out << "\\\\"; break;
      case '\b': out << "\\b"; break;
      case '\f': out << "\\f"; break;
      case '\n': out << "\\n"; break;
      case '\r': out << "\\r"; break;
      case '\t': out << "\\t"; break;
      default:
        if (c < 0x20) {
          out << "\\u" << std::hex << std::setw(4) << std::setfill('0') << static_cast<int>(c);
        } else {
          out << static_cast<char>(c);
        }
    }
  }
  out << '"';
  return out.str();
}

inline std::string dump(const Value& v) {
  std::ostringstream out;
  switch (v.type) {
    case Type::Null:
      out << "null";
      break;
    case Type::Bool:
      out << (v.bool_val ? "true" : "false");
      break;
    case Type::Number:
      if (!std::isfinite(v.num_val)) {
        out << "null";
      } else if (std::fabs(v.num_val - std::llround(v.num_val)) < 1e-12 &&
                 std::fabs(v.num_val) < 1e15) {
        out << static_cast<long long>(std::llround(v.num_val));
      } else {
        out << std::setprecision(10) << v.num_val;
      }
      break;
    case Type::String:
      out << escape_str(v.str_val);
      break;
    case Type::Array: {
      out << '[';
      for (size_t i = 0; i < v.arr_val.size(); ++i) {
        if (i > 0) out << ',';
        out << dump(v.arr_val[i]);
      }
      out << ']';
      break;
    }
    case Type::Object: {
      out << '{';
      bool first = true;
      for (const auto& kv : v.obj_val) {
        if (!first) out << ',';
        first = false;
        out << escape_str(kv.first) << ':' << dump(kv.second);
      }
      out << '}';
      break;
    }
  }
  return out.str();
}

class Parser {
 public:
  explicit Parser(const std::string& src) : s_(src), pos_(0) {}

  Value parse() {
    skip_ws();
    Value v = parse_value();
    skip_ws();
    if (pos_ != s_.size()) {
      throw std::runtime_error("Trailing characters in JSON");
    }
    return v;
  }

 private:
  const std::string& s_;
  size_t pos_;

  void skip_ws() {
    while (pos_ < s_.size() && std::isspace(static_cast<unsigned char>(s_[pos_]))) {
      ++pos_;
    }
  }

  char peek() const {
    if (pos_ >= s_.size()) throw std::runtime_error("Unexpected end of JSON");
    return s_[pos_];
  }

  char get() {
    char c = peek();
    ++pos_;
    return c;
  }

  Value parse_value() {
    skip_ws();
    char c = peek();
    if (c == 'n') return parse_null();
    if (c == 't' || c == 'f') return parse_bool();
    if (c == '"') return Value::make_str(parse_string());
    if (c == '[') return parse_array();
    if (c == '{') return parse_object();
    if (c == '-' || std::isdigit(static_cast<unsigned char>(c))) return parse_number();
    throw std::runtime_error(std::string("Unexpected JSON token: ") + c);
  }

  Value parse_null() {
    if (s_.compare(pos_, 4, "null") != 0) throw std::runtime_error("Invalid null");
    pos_ += 4;
    return Value::make_null();
  }

  Value parse_bool() {
    if (s_.compare(pos_, 4, "true") == 0) {
      pos_ += 4;
      return Value::make_bool(true);
    }
    if (s_.compare(pos_, 5, "false") == 0) {
      pos_ += 5;
      return Value::make_bool(false);
    }
    throw std::runtime_error("Invalid boolean");
  }

  std::string parse_string() {
    if (get() != '"') throw std::runtime_error("Expected '\"'");
    std::string out;
    while (pos_ < s_.size()) {
      char c = get();
      if (c == '"') return out;
      if (c == '\\') {
        char e = get();
        switch (e) {
          case '"': out.push_back('"'); break;
          case '\\': out.push_back('\\'); break;
          case '/': out.push_back('/'); break;
          case 'b': out.push_back('\b'); break;
          case 'f': out.push_back('\f'); break;
          case 'n': out.push_back('\n'); break;
          case 'r': out.push_back('\r'); break;
          case 't': out.push_back('\t'); break;
          case 'u': {
            if (pos_ + 4 > s_.size()) throw std::runtime_error("Invalid unicode escape");
            unsigned int cp = std::stoul(s_.substr(pos_, 4), nullptr, 16);
            pos_ += 4;
            if (cp < 0x80) {
              out.push_back(static_cast<char>(cp));
            } else {
              out.push_back('?');
            }
            break;
          }
          default: throw std::runtime_error("Invalid escape sequence");
        }
      } else {
        out.push_back(c);
      }
    }
    throw std::runtime_error("Unterminated string");
  }

  Value parse_number() {
    size_t start = pos_;
    if (s_[pos_] == '-') ++pos_;
    while (pos_ < s_.size() && std::isdigit(static_cast<unsigned char>(s_[pos_]))) ++pos_;
    if (pos_ < s_.size() && s_[pos_] == '.') {
      ++pos_;
      while (pos_ < s_.size() && std::isdigit(static_cast<unsigned char>(s_[pos_]))) ++pos_;
    }
    if (pos_ < s_.size() && (s_[pos_] == 'e' || s_[pos_] == 'E')) {
      ++pos_;
      if (pos_ < s_.size() && (s_[pos_] == '+' || s_[pos_] == '-')) ++pos_;
      while (pos_ < s_.size() && std::isdigit(static_cast<unsigned char>(s_[pos_]))) ++pos_;
    }
    double val = std::stod(s_.substr(start, pos_ - start));
    return Value::make_num(val);
  }

  Value parse_array() {
    get();  // '['
    Value arr = Value::make_arr();
    skip_ws();
    if (peek() == ']') {
      get();
      return arr;
    }
    while (true) {
      arr.arr_val.push_back(parse_value());
      skip_ws();
      char c = get();
      if (c == ']') break;
      if (c != ',') throw std::runtime_error("Expected ',' or ']' in array");
    }
    return arr;
  }

  Value parse_object() {
    get();  // '{'
    Value obj = Value::make_obj();
    skip_ws();
    if (peek() == '}') {
      get();
      return obj;
    }
    while (true) {
      skip_ws();
      std::string key = parse_string();
      skip_ws();
      if (get() != ':') throw std::runtime_error("Expected ':' in object");
      obj.obj_val[key] = parse_value();
      skip_ws();
      char c = get();
      if (c == '}') break;
      if (c != ',') throw std::runtime_error("Expected ',' or '}' in object");
    }
    return obj;
  }
};

inline Value parse(const std::string& src) { return Parser(src).parse(); }

}  // namespace json_mini
