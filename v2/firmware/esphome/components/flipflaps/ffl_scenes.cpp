#include "ffl_scenes.h"

#include <algorithm>
#include <cmath>
#include <cstdio>
#include <deque>

#include "ffl_canvas.h"

namespace flipflaps {

namespace {

constexpr float kPi = 3.14159265f;

// ---------------------------------------------------------------- Life
class Life : public Scene {
 public:
  const char* name() const override { return "life"; }
  void begin(uint16_t w, uint16_t h, uint32_t seed) override {
    Scene::begin(w, h, seed);
    cur_.resize(w, h);
    seed_board();
  }
  uint32_t render(Bitmap& out, uint32_t) override {
    if (first_) { first_ = false; out = cur_; return 600; }
    Bitmap nxt(w_, h_);
    size_t alive = 0;
    for (int y = 0; y < h_; ++y)
      for (int x = 0; x < w_; ++x) {
        int n = 0;
        for (int dy = -1; dy <= 1; ++dy)
          for (int dx = -1; dx <= 1; ++dx)
            if (dx || dy) n += cur_.get((x + dx + w_) % w_, (y + dy + h_) % h_);
        const bool v = cur_.get(x, y) ? (n == 2 || n == 3) : (n == 3);
        nxt.set(x, y, v);
        alive += v;
      }
    // reseed when it dies out or loops (short-period detection by hash)
    uint32_t hsh = 2166136261u;
    for (uint8_t b : nxt.raw()) hsh = (hsh ^ b) * 16777619u;
    bool loop = false;
    for (uint32_t old : history_) loop |= (old == hsh);
    history_.push_back(hsh);
    if (history_.size() > 12) history_.pop_front();
    cur_ = nxt;
    if (alive < size_t(w_ * h_) / 40 || loop) {
      if (++stale_ > 6) { seed_board(); stale_ = 0; }
    }
    out = cur_;
    return 600;
  }

 private:
  void seed_board() {
    history_.clear();
    for (int y = 0; y < h_; ++y)
      for (int x = 0; x < w_; ++x) cur_.set(x, y, frand() < 0.33f);
  }
  Bitmap cur_;
  std::deque<uint32_t> history_;
  int stale_ = 0;
  bool first_ = true;
};

// ---------------------------------------------------------------- Waves
class Waves : public Scene {
 public:
  const char* name() const override { return "waves"; }
  uint32_t render(Bitmap& out, uint32_t t) override {
    const float s = t / 1000.0f;
    for (int y = 0; y < h_; ++y)
      for (int x = 0; x < w_; ++x) {
        float v = std::sin(x * 0.35f + s * 1.1f) + std::sin((x * 0.6f + y) * 0.22f - s * 0.7f) +
                  std::sin(std::sqrt(float((x - w_ / 2) * (x - w_ / 2) + (y - h_ / 2) * (y - h_ / 2))) * 0.45f - s * 1.6f);
        out.set(x, y, dither(x, y, (v + 3.0f) / 6.0f));
      }
    return 250;
  }
};

// ---------------------------------------------------------------- Plasma
class Plasma : public Scene {
 public:
  const char* name() const override { return "plasma"; }
  uint32_t render(Bitmap& out, uint32_t t) override {
    const float s = t / 1000.0f;
    for (int y = 0; y < h_; ++y)
      for (int x = 0; x < w_; ++x) {
        const float u = x / 9.0f, v = y / 9.0f;
        float p = std::sin(u + s * 0.5f) + std::sin(v * 1.3f - s * 0.37f) + std::sin((u + v) * 0.7f + s * 0.23f) +
                  std::sin(std::sqrt(u * u + v * v) * 1.5f - s * 0.6f);
        out.set(x, y, std::sin(p * kPi * 0.5f) > 0.0f);
      }
    return 400;
  }
};

// ---------------------------------------------------------------- Ripple
class Ripple : public Scene {
 public:
  const char* name() const override { return "ripple"; }
  uint32_t render(Bitmap& out, uint32_t t) override {
    if (t >= next_drop_) {
      drops_.push_back({float(rnd() % w_), float(rnd() % h_), t});
      if (drops_.size() > 3) drops_.erase(drops_.begin());
      next_drop_ = t + 2500 + rnd() % 2500;
    }
    out.clear();
    for (auto& d : drops_) {
      const float r = (t - d.t0) / 1000.0f * 9.0f;
      for (int y = 0; y < h_; ++y)
        for (int x = 0; x < w_; ++x) {
          const float dd = std::sqrt((x - d.x) * (x - d.x) + (y - d.y) * (y - d.y));
          if (std::fabs(dd - r) < 0.75f || std::fabs(dd - r * 0.6f) < 0.6f) out.toggle(x, y);
        }
    }
    return 200;
  }

 private:
  struct Drop { float x, y; uint32_t t0; };
  std::vector<Drop> drops_;
  uint32_t next_drop_ = 0;
};

// ---------------------------------------------------------------- Rain
class Rain : public Scene {
 public:
  const char* name() const override { return "rain"; }
  void begin(uint16_t w, uint16_t h, uint32_t seed) override {
    Scene::begin(w, h, seed);
    head_.assign(w, -100);
    len_.assign(w, 4);
  }
  uint32_t render(Bitmap& out, uint32_t) override {
    out.clear();
    for (int x = 0; x < w_; ++x) {
      if (head_[x] - len_[x] > h_ || head_[x] < -50) {
        if (frand() < 0.08f) { head_[x] = 0; len_[x] = 3 + rnd() % 8; }
        else head_[x] = -100;
      } else {
        head_[x]++;
      }
      for (int k = 0; k < len_[x]; ++k) out.set(x, head_[x] - k, true);
    }
    return 120;
  }

 private:
  std::vector<int> head_, len_;
};

// ---------------------------------------------------------------- Text
class Text : public Scene {
 public:
  const char* name() const override { return "text"; }
  void set_text(const std::string& s) override { text_ = s; offset_ = 0; }
  uint32_t render(Bitmap& out, uint32_t) override {
    out.clear();
    Canvas c(out);
    const int scale = h_ >= 24 ? 2 : 1;
    const int tw = Canvas::text_width(text_, scale);
    const int y = (h_ - 7 * scale) / 2;
    if (tw <= w_) {
      c.text((w_ - tw) / 2, y, text_, true, scale);
      return 1000;
    }
    c.text(w_ - offset_, y, text_, true, scale);
    offset_ = (offset_ + scale) % (tw + w_);
    return 150;
  }

 private:
  std::string text_ = "FLIPFLAPS";
  int offset_ = 0;
};

// ---------------------------------------------------------------- Clock
class Clock : public Scene {
 public:
  const char* name() const override { return "clock"; }
  void set_time(int h, int m, int s) override { h_now_ = h; m_now_ = m; s_now_ = s; have_ = true; }
  uint32_t render(Bitmap& out, uint32_t t) override {
    out.clear();
    Canvas c(out);
    int hh = h_now_, mm = m_now_;
    if (!have_) { hh = int(t / 3600000) % 24; mm = int(t / 60000) % 60; }
    char buf[8];
    std::snprintf(buf, sizeof buf, "%02d:%02d", hh, mm);
    if (Canvas::text_width(buf, 1) - 1 > w_ && h_ >= 15) {
      // too narrow for "HH:MM" (a single 16x16 module): hours over minutes
      char hb[4], mb[4];
      std::snprintf(hb, sizeof hb, "%02d", hh);
      std::snprintf(mb, sizeof mb, "%02d", mm);
      const int tw = Canvas::text_width(hb, 1) - 1;
      const int top = (h_ - 15) / 2;
      c.text((w_ - tw) / 2, top, hb, true, 1);
      c.text((w_ - tw) / 2, top + 8, mb, true, 1);
      return 1000;
    }
    int scale = 1;
    while (Canvas::text_width(buf, scale + 1) <= w_ && 7 * (scale + 1) <= h_) ++scale;
    const int tw = Canvas::text_width(buf, scale) - scale;
    c.text((w_ - tw) / 2, (h_ - 7 * scale) / 2, buf, true, scale);
    return 1000;
  }
  FlipOrder preferred_order() const override { return FlipOrder::ColumnWipe; }

 private:
  int h_now_ = 12, m_now_ = 0, s_now_ = 0;
  bool have_ = false;
};

// ---------------------------------------------------------------- Bounce
class Bounce : public Scene {
 public:
  const char* name() const override { return "bounce"; }
  void begin(uint16_t w, uint16_t h, uint32_t seed) override {
    Scene::begin(w, h, seed);
    for (int i = 0; i < 3; ++i) balls_.push_back({frand() * w, frand() * h, 0.6f + frand(), 0.4f + frand(), 1 + int(rnd() % 3)});
  }
  uint32_t render(Bitmap& out, uint32_t) override {
    out.clear();
    Canvas c(out);
    for (auto& b : balls_) {
      b.x += b.vx; b.y += b.vy;
      if (b.x < b.r || b.x > w_ - 1 - b.r) b.vx = -b.vx;
      if (b.y < b.r || b.y > h_ - 1 - b.r) b.vy = -b.vy;
      c.circle(int(b.x), int(b.y), b.r, true, true);
    }
    return 150;
  }

 private:
  struct Ball { float x, y, vx, vy; int r; };
  std::vector<Ball> balls_;
};

// ---------------------------------------------------------------- Noise ("lava")
class Lava : public Scene {
 public:
  const char* name() const override { return "lava"; }
  uint32_t render(Bitmap& out, uint32_t t) override {
    const float s = t / 1000.0f;
    for (int y = 0; y < h_; ++y)
      for (int x = 0; x < w_; ++x) {
        float v = 0;
        for (int k = 0; k < 4; ++k) {
          const float cx = w_ * (0.5f + 0.4f * std::sin(s * (0.21f + 0.07f * k) + k * 1.7f));
          const float cy = h_ * (0.5f + 0.4f * std::cos(s * (0.17f + 0.05f * k) + k));
          v += 30.0f / (1.0f + (x - cx) * (x - cx) + (y - cy) * (y - cy));
        }
        out.set(x, y, v > 0.55f);
      }
    return 300;
  }
};

// ---------------------------------------------------------------- Checker (calibration)
class Checker : public Scene {
 public:
  const char* name() const override { return "checker"; }
  uint32_t render(Bitmap& out, uint32_t) override {
    phase_ = !phase_;
    for (int y = 0; y < h_; ++y)
      for (int x = 0; x < w_; ++x) out.set(x, y, ((x + y) & 1) ^ phase_);
    return 3000;
  }

 private:
  bool phase_ = false;
};

// ---------------------------------------------------------------- Image / blank / full
class Image : public Scene {
 public:
  const char* name() const override { return "image"; }
  void set_image(const Bitmap& b) override { img_ = b; }
  uint32_t render(Bitmap& out, uint32_t) override {
    out.clear();
    for (int y = 0; y < h_ && y < img_.height(); ++y)
      for (int x = 0; x < w_ && x < img_.width(); ++x) out.set(x, y, img_.get(x, y));
    return 5000;
  }
  FlipOrder preferred_order() const override { return FlipOrder::Diagonal; }

 private:
  Bitmap img_;
};

class Solid : public Scene {
 public:
  explicit Solid(bool on) : on_(on) {}
  const char* name() const override { return on_ ? "all_on" : "all_off"; }
  uint32_t render(Bitmap& out, uint32_t) override { out.fill(on_); return 60000; }
  FlipOrder preferred_order() const override { return FlipOrder::CenterOut; }

 private:
  bool on_;
};

// ---------------------------------------------------------------- Value bar (HA sensor)
class Gauge : public Scene {
 public:
  const char* name() const override { return "gauge"; }
  void set_value(float v) override { v_ = v; }
  void set_text(const std::string& s) override { label_ = s; }
  uint32_t render(Bitmap& out, uint32_t) override {
    out.clear();
    Canvas c(out);
    c.text(1, 0, label_, true, 1);
    const int bh = std::max(1, h_ - 9);
    const int bw = int((w_ - 2) * std::min(1.0f, std::max(0.0f, v_)));
    c.rect(0, 8, w_, bh, true, false);
    c.rect(1, 9, bw, bh - 2, true, true);
    return 2000;
  }
  FlipOrder preferred_order() const override { return FlipOrder::ColumnWipe; }

 private:
  float v_ = 0.5f;
  std::string label_ = "VALUE";
};

template <class T>
std::unique_ptr<Scene> make() { return std::unique_ptr<Scene>(new T()); }

// every scene, in menu order: scene_names() and make_scene() both read this
const struct {
  const char* name;
  std::unique_ptr<Scene> (*make)();
} kScenes[] = {
    {"life", make<Life>},     {"waves", make<Waves>},   {"plasma", make<Plasma>},
    {"ripple", make<Ripple>}, {"rain", make<Rain>},     {"text", make<Text>},
    {"clock", make<Clock>},   {"bounce", make<Bounce>}, {"lava", make<Lava>},
    {"checker", make<Checker>}, {"image", make<Image>}, {"gauge", make<Gauge>},
    {"all_on", [] { return std::unique_ptr<Scene>(new Solid(true)); }},
    {"all_off", [] { return std::unique_ptr<Scene>(new Solid(false)); }},
};

}  // namespace

std::vector<std::string> scene_names() {
  std::vector<std::string> v;
  for (const auto& s : kScenes) v.push_back(s.name);
  return v;
}

std::unique_ptr<Scene> make_scene(const std::string& n) {
  for (const auto& s : kScenes)
    if (n == s.name) return s.make();
  return nullptr;
}

void Player::play(std::unique_ptr<Scene> s, uint32_t now_ms, uint32_t seed) {
  scene_ = std::move(s);
  if (!scene_) return;
  scene_->begin(engine_.target().width(), engine_.target().height(), seed);
  t0_ = now_ms;
  next_ = now_ms;
  if (follow_scene_order) engine_.set_order(scene_->preferred_order());
}

void Player::update(uint32_t now_ms) {
  if (!scene_) return;
  if (int32_t(now_ms - next_) < 0) return;
  if (!engine_.idle()) return;  // let the previous frame finish flipping
  uint32_t wait = scene_->render(engine_.target(), now_ms - t0_);
  engine_.commit();
  next_ = now_ms + std::max(wait, min_frame_ms);
}

}  // namespace flipflaps
