// fliphex/scenes.h - generative content. Each scene renders a full target
// frame; the Engine works out which pixels actually need to flip.
#pragma once
#include <cstdint>
#include <memory>
#include <string>
#include <vector>

#include "fliphex/bitmap.h"
#include "fliphex/engine.h"

namespace fliphex {

class Scene {
 public:
  virtual ~Scene() = default;
  virtual const char* name() const = 0;
  virtual void begin(uint16_t w, uint16_t h, uint32_t seed) {
    w_ = w;
    h_ = h;
    rng_ = seed | 1u;
  }
  // Draw the frame for time t_ms (since begin). Return ms until the next
  // frame is wanted (the Player also waits for the flips to finish).
  virtual uint32_t render(Bitmap& out, uint32_t t_ms) = 0;
  virtual FlipOrder preferred_order() const { return FlipOrder::Fastest; }
  // Optional inputs from Home Assistant / the UI
  virtual void set_text(const std::string&) {}
  virtual void set_time(int, int, int) {}
  virtual void set_value(float) {}
  virtual void set_image(const Bitmap&) {}

 protected:
  uint32_t rnd() {  // xorshift32
    rng_ ^= rng_ << 13;
    rng_ ^= rng_ >> 17;
    rng_ ^= rng_ << 5;
    return rng_;
  }
  float frand() { return (rnd() & 0xFFFFFF) / float(0x1000000); }
  uint16_t w_ = 0, h_ = 0;
  uint32_t rng_ = 1;
};

std::unique_ptr<Scene> make_scene(const std::string& name);
std::vector<std::string> scene_names();

// Ordered-dither threshold (4x4 Bayer) for showing grey levels with dots.
inline bool dither(int x, int y, float v) {
  static const uint8_t b[16] = {0, 8, 2, 10, 12, 4, 14, 6, 3, 11, 1, 9, 15, 7, 13, 5};
  return v * 16.0f > b[(y & 3) * 4 + (x & 3)] + 0.5f;
}

// Glue: runs a scene into an engine with frame pacing.
class Player {
 public:
  explicit Player(Engine& e) : engine_(e) {}
  void play(std::unique_ptr<Scene> s, uint32_t now_ms, uint32_t seed = 1234);
  void stop() { scene_.reset(); }
  Scene* scene() { return scene_.get(); }
  // call often; draws a new frame when the engine has caught up
  void update(uint32_t now_ms);
  bool follow_scene_order = true;
  uint32_t min_frame_ms = 0;  // e.g. quiet mode: at most one frame / N ms

 private:
  Engine& engine_;
  std::unique_ptr<Scene> scene_;
  uint32_t t0_ = 0, next_ = 0;
};

}  // namespace fliphex
