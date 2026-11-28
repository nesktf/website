+++
[BLOG_ENTRY]
title = "When your game is actually a database in disguise"
subtitle = "Or how sparse sets are an awesome data structure"
timestamp = 1795873861
slug = "1795873861-when-your-game-is-actually-a-database-in-disguise"
tags = ["programming", "cpp", "gamedev"]
+++

I've been absent for quite some time since the last blogpost where I mentioned that I was porting
the old MC Beta 1.7.3 to C++. Well, in all that time I actully succeeded and made a mostly
functioning game client. I'll attach some pictures here:

![world_renderer](%%DIR%%/world_rendered.jpg "The first time a world was rendered")

![amogus_sheep](%%DIR%%/amogus_sheep.png "The mysterious amogus sheep")

![pack](%%DIR%%/pack.png "I went to the pack.png seed, borrowed some textures from VoxeLibre")

![mari_port](%%DIR%%/fumo_game.jpg "I even ported it to the switch")

It took me around 5 months, it's been quite a journey and I learned a lot from this codebase; both
what to do and what not to do since Notch's code can be quite horrendous sometimes :p

Including tests, the thing ended up taking almost 90k LoC. It would have been quite a bit more but
I didn't port the server or the client networking code:

```sh
~/d/nativebeta_legacy λ cloc . --vcs=git
     226 text files.
     223 unique files.
       3 files ignored.

github.com/AlDanial/cloc v 2.10  T=2.64 s (84.6 files/s, 40828.5 lines/s)
-------------------------------------------------------------------------------
Language                     files          blank        comment           code
-------------------------------------------------------------------------------
C++                            110           8031            178          56824
C/C++ Header                   100           5127           3172          26468
C                                2            686            938           5341
CMake                            3             41             30            271
Java                             2             41              5            249
Bourne Shell                     2             16              0             85
Python                           1             11              0             72
YAML                             1              9              0             29
Text                             2              1              0             24
-------------------------------------------------------------------------------
SUM:                           223          13963           4323          89363
-------------------------------------------------------------------------------
```

I would like to release this thing but if I do the big M will probably kill me on my sleep, it has
happened before with other b1.7.3 C++ ports. So instead I'm using it as a reference point to
learn and make my own voxel game engine that is compatible with b1.7.3 worlds!

## Engine architecture
The main thing that I wanted from the start was a native mod API, I want to be able to make some
mods from day one of the engine existing and maybe even port some MC mods too.

For this I think there is no better option than to use Lua; I implement all the performance
critical parts in C++ (the noise generators, the chunk data manipulation, most of the rendering
systems, etc.) and all the remaining gameplay logic is implemented in Lua. It would end up being
something similar to [luanti](https://www.luanti.org/en/) (formerly minetest).

I decided to use LuaJIT as the Lua backend since we still have some user defined subsystems in
the engine that are performance critical, mainly chunk generation, and it is also pretty nice
having FFI for calling engine functions directly sometimes.

What I would like to talk about here is the design decisions that I've made to let users in Lua
register blocks, entities, items, chunk generators, and many other random things. I ended up using
sort of an ECS lite architecture for all the registry subsystems, if you know how ECS are usually
implemented you probably know how things will go next.

## Sparse sets
The main data structure that handles all the user made data is the old reliable sparse set. The
main idea is that you have two vectors (or three if you need deletion) that track your data state:
One "sparse" that just holds indices and one "dense" that holds your actual data.

This allows you to register any kind of data in a cache friendly way while keeping stable
references via handles. These handles are just an index to the sparse data, that then points
to the dense data; you add an extra indirection using the index stored in the sparse vector. 

![sparse_set](%%DIR%%/sparse_set.png "Sparse set vectors (stolen from https://pvigier.github.io)")

This trick also helps us optimize for space; The user data will probably be the most memory heavy
part of the data structure, so keeping it tightly packed in the dense vector helps us use less
memory in the long run at the cost of allocating a big array of integers (for 65536 entries we have
an upfront cost of `65536*sizeof(u32)` which is around 256 KiB).

Let me give you some code for an actual example:

```cpp

using SparseHandle = u32;

template<typename T>
class SparseSet {
public:
  static constexpr SparseHandle INVALID_HANDLE = (SparseHandle)-1;

public:
  // we fill the sparse vec with invalid handles at the start
  SparseSet(size_t capacity) : _dense(), _sparse(INVALID_HANDLE, capacity) {}

public:
  bool insert(SparseHandle index, T obj) {
    if (index > _sparse.size() || _sparse[index] != INVALID_HANDLE) {
      // we already have an object here, nothing gets inserted
      return false; 
    }
    // we add the thing to the dense vector and update the handle
    const u32 obj_pos = (u32)_dense.size();
    _dense.push_back(obj);
    _sparse[index] = obj_pos;
    return true;
  }

  T* at(SparseHandle index) {
    if (index > _sparse.size() || _sparse[index] == INVALID_HANDLE) {
      return nullptr;
    }
    return &_dense[_sparse[_index]];
  }

  SparseHandle find_spot() const {
    if (_dense.size() == _sparse.size()) {
      return INVALID_HANDLE;
    }
    size_t p = 0;
    while (p < _sparse.size() && _sparse[p] != INVALID_HANDLE) {
      ++p;
    }
    return p == _sparse.size() ? INVALID_HANDLE : (SparseHandle)p;
  }

private:
  Vec<T> _dense;
  Vec<u32> _sparse;
};

struct Block { /* ... */ };

int main() {
  SparseSet<Block> blocks(0xFFFF);
  blocks.insert(1, Block{"minecraft:stone"});
  blocks.insert(24, Block{"minecraft:sandstone"}); // we can add them out of order
  blocks.insert(2, Block{"minecraft:dirt"});

  // if you don't care about an specific index
  const auto p = blocks.find_spot();
  assert(p != SparseSet<Block>::INVALID_HANDLE);
  blocks.insert(p, Blocks{"gregtech:processing_array"}) // i miss my dear PA

  assert(blocks.at(1) != nullptr && *blocks.at(1) == Block{"minecraft:stone"});
  assert(blocks.at(24) != nullptr && *blocks.at(24) == Block{"minecraft:sandstone"});
  assert(blocks.at(2) != nullptr && *blocks.at(2) == Block{"minecraft:dirt"});
  assert(blocks.at(p) != nullptr && *blocks.at(p) == Block{"gregtech:processing_array"});
}
```

## Block registry
In the case of blocks and items I opted for maintaining backward compatibility and reserved the
first 256 block entries for vanilla blocks and the first 2268 entries for vanilla items. This way
if a mod relies on the ids being in specific ranges nothing should (hopefuly) break.

At the moment, block data is just a simple struct with a namespaced name like how modern minecraft
handles ids, some (optional) Lua hooks and some extra random properties that we might need for the
main game logic. We define a singleton class that manages all the block insertion operations, that
is the part that will be called from Lua.

```cpp

using BlockId = SparseHandle;

// this is managed from the lua side, BlockType uses it just as an opaque handle
struct BlockHooks {
  BlockHooks(sol::state_view lua_) : lua(lua_) {}

  sol::state_view lua;
  sol::function on_interact{};
  sol::function on_neighbor_change{};
  sol::function on_placed{};
  sol::function on_broken{};
  sol::function on_tick{};
  sol::function on_redstone_update{};
  Optional<TileEntityHooks> te{};
};

class BlockType {
private:
  friend class BlockRegistry;

private:
  BlockId _id;
  NamespacedKey _key;
  Unq<BlockHooks> _lua_hooks; // alias for std::unique_ptr

public:
  Archetype archetype = Archetype::Cube;
  Material material = Material::rock();
  RenderPass render_pass = RenderPass::Solid;
  RenderShape render_shape = RenderShape::Cube;
  StepSound step_sound = StepSound::stone();

  f32 hardness = 1.5f;
  f32 resistance = 10.0f;
  f32 slipperiness = 0.6f;

  ItemToolId harvest_tool = -1;
  MiningLevelId min_mining_level = NTVB_MINING_LEVEL_NONE;

  u8 light_opacity = 255;
  u8 light_emission = 0;

  u8 redstone_flags = REDSTONE_CONDUCTOR_FLAG;
  RedstoneRole redstone_role = RedstoneRole::None;
  PushReaction push_reaction = PushReaction::Normal;
  u8 flags = OPAQUE_FLAG | SOLID_FLAG | COLLIDABLE_FLAG;

  AABB aabb{0.0, 0.0, 0.0, 1.0, 1.0, 1.0};
  Array<u32, 6> face_textures{0, 0, 0, 0, 0, 0};

  BlockId drop_item_id = -1;
  u16 drop_count = 1;
  u8 drop_meta = 0;
  f32 drop_chance = 1.0f;
};

class BlockRegistry {
public:
  static constexpr u32 MAX_BLOCK_COUNT = 65535;

public:
  static void initialize();
  static void destroy();

public:
  // SvExpect is just std::expected<T, std::string_view>, Ref is std::reference_wrapper
  static SvExpect<Ref<BlockType>> register_block(const NamespacedKey& key,
                                                 Unq<BlockHooks> hooks = nullptr);

public:
  static BlockId find_id(const NamespacedKey& key) noexcept;
  static NullRef<const BlockType> find(const NamespacedKey& key) noexcept;
  static const BlockType& get(BlockId id) noexcept;
};
```

BlockType can only be created inside the block registry to avoid invalid state. The registry
internal state is just a sparse set + a hashmap for mapping key -> SparseHandle

```cpp

namespace {

struct Self {
  SparseSet<BlockType> blocks(BlockRegistry::MAX_BLOCK_COUNT);
  std::unordered_map<NamespacedKey, BlockId, NamespacedKey::Hash> key_to_id;
} self;

} // namespace

void BlockRegistry::initialize() {
  // register default blocks here
}

void BlockRegistry::destroy() {
  self.blocks.clear();
  self.key_to_id.clear();
}

SvExpect<Ref<BlockType>> BlockRegistry::register_block(const NamespacedKey& key,
                                                       Unq<BlockHooks> hooks) {
  SparseHandle target;
  if (key.key_namespace() == "minecraft") {
    // register block in the 0-255 id range
    SparseHandle pos = BlockMap::find(key.key_name()); // lookup for block name -> vanilla id
    if (self.blocks.at(pos) != SparseSet<BlockType>::INVALID_HANDLE) {
      return unexpected<std::string_view>("BlockType already registered");
    }
    target = pos;
  } else {
    target = self.blocks.find_spot();
  }
  if (target == SparseSet<BlockType>::INVALID_HANDLE) {
    return unexpected<std::string_view>("Block registry is full");
  }
  auto& ref = self.blocks.insert(target, BlockType{(BlockId)target, key, std::move(hooks)});
  self.key_to_id.emplace(key, (BlockId)target);
  return ref; // reference for the Lua handler to modify extra properties after construction
}
```

In the Lua side we just pass a table with some basic data, if we provide some callbacks they
get automatically put inside a `BlockHooks` to be called later when the world does any relevant
block operations.

```lua
function ntvb.initialize_mod(mod)
  mod.set_name("gregtech")
  -- id is just the internal sparse set handle
  local id = ntvb.register_block("stainless_steel_casing", {
    archetype = "cube",
    material = "metal",
    hardness = 3.5,
    resistance = 20.0,
    light_opacity = 255,
    light_emission = 14,
    textures = {
      all = 42,
      up = 43
    },
    min_mining_level = 1,
    harvest_tool = "pickaxe",
    on_interact = function(world, x, y, z, player)
      print(string.format("Casing broken at %f %f %f!!!", x, y, z))
      return true
    end,
  })
  assert(ntvb.find_block_id("gregtech:stainless_steel_casing") == id)
  assert(ntvb.find_block(2).name == "minecraft:dirt")
end
```

## What's next
I actually almost finished implementing all the relevant subsystems for the main engine module,
but there are too many of them, so I can't explain them all in a single post.

I will come back later to talk about other parts that I found fun to implement, like chunk
generation or how I'm exposing the perlin noise generator in Lua using FFI for a very cool 
optimization.

For now I started to design the client rendering side, I think it will take a while more before
I have the game in a playable state but it will absolutely will be worth it in the end.
