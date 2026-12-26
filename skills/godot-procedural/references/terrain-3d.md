# Terrain meshes, threaded chunks, noise images (compiled by the tests)

## Heightmap terrain chunk: mesh + HeightMapShape3D collision
```gdscript
extends StaticBody3D

@export var noise: FastNoiseLite
@export var resolution := 64  # quads per side
@export var spacing := 1.0
@export var amplitude := 12.0
@export var material: Material


func _ready() -> void:
	if noise == null:
		noise = FastNoiseLite.new()
	build(Vector2i.ZERO)


func build(chunk: Vector2i) -> void:
	var verts := resolution + 1
	var heights := PackedFloat32Array()
	heights.resize(verts * verts)
	var origin := Vector2(chunk) * resolution
	for z in verts:
		for x in verts:
			heights[z * verts + x] = noise.get_noise_2d(origin.x + x, origin.y + z) * amplitude

	var st := SurfaceTool.new()
	st.begin(Mesh.PRIMITIVE_TRIANGLES)
	var half := resolution * spacing * 0.5
	for z in verts:
		for x in verts:
			st.set_uv(Vector2(x, z) / resolution)
			st.add_vertex(Vector3(x * spacing - half, heights[z * verts + x], z * spacing - half))
	for z in resolution:
		for x in resolution:
			var i := z * verts + x
			st.add_index(i)
			st.add_index(i + 1)
			st.add_index(i + verts)
			st.add_index(i + 1)
			st.add_index(i + verts + 1)
			st.add_index(i + verts)
	st.generate_normals()
	if material:
		st.set_material(material)
	var mi := MeshInstance3D.new()
	mi.mesh = st.commit()
	add_child(mi)

	var shape := HeightMapShape3D.new()
	shape.map_width = verts
	shape.map_depth = verts
	shape.map_data = heights
	var col := CollisionShape3D.new()
	col.shape = shape
	col.scale = Vector3(spacing, 1.0, spacing)  # heightmap cells are 1 unit apart
	add_child(col)
```

## Threaded chunk streaming (worker builds arrays, main thread adds nodes)
```gdscript
extends Node3D

@export var chunk_size := 32.0
@export var view_chunks := 3
@export var player: Node3D

var noise := FastNoiseLite.new()
var _loaded: Dictionary[Vector2i, Node3D] = {}
var _pending: Dictionary[Vector2i, int] = {}


func _process(_delta: float) -> void:
	if player == null:
		return
	var center := Vector2i(floori(player.global_position.x / chunk_size), floori(player.global_position.z / chunk_size))
	for x in range(center.x - view_chunks, center.x + view_chunks + 1):
		for z in range(center.y - view_chunks, center.y + view_chunks + 1):
			var c := Vector2i(x, z)
			if not _loaded.has(c) and not _pending.has(c):
				_pending[c] = WorkerThreadPool.add_task(_build_arrays.bind(c), false, "chunk %s" % c)
	for c: Vector2i in _loaded.keys():
		if absi(c.x - center.x) > view_chunks + 1 or absi(c.y - center.y) > view_chunks + 1:
			_loaded[c].queue_free()
			_loaded.erase(c)


func _height(x: float, z: float) -> float:
	return noise.get_noise_2d(x, z) * 8.0


func _build_arrays(c: Vector2i) -> void:
	# Worker thread: pure data only. No add_child, no node access.
	var verts := PackedVector3Array()
	var normals := PackedVector3Array()
	var n := 16
	var step := chunk_size / n
	for z in n + 1:
		for x in n + 1:
			var wx := c.x * chunk_size + x * step
			var wz := c.y * chunk_size + z * step
			verts.append(Vector3(x * step, _height(wx, wz), z * step))
			# From the height function, not the triangles: no lighting seams between chunks
			normals.append(Vector3(_height(wx - step, wz) - _height(wx + step, wz), 2.0 * step,
					_height(wx, wz - step) - _height(wx, wz + step)).normalized())
	var idx := PackedInt32Array()
	for z in n:
		for x in n:
			var i := z * (n + 1) + x
			idx.append_array([i, i + 1, i + n + 1, i + 1, i + n + 2, i + n + 1])
	var arrays := []
	arrays.resize(Mesh.ARRAY_MAX)
	arrays[Mesh.ARRAY_VERTEX] = verts
	arrays[Mesh.ARRAY_NORMAL] = normals
	arrays[Mesh.ARRAY_INDEX] = idx
	_finish.call_deferred(c, arrays)


func _exit_tree() -> void:
	for task: int in _pending.values():
		WorkerThreadPool.wait_for_task_completion(task)  # never free this node while a worker uses it
	_pending.clear()


func _finish(c: Vector2i, arrays: Array) -> void:
	if not _pending.has(c):
		return  # left the tree meanwhile
	WorkerThreadPool.wait_for_task_completion(_pending[c])
	_pending.erase(c)
	var mesh := ArrayMesh.new()
	mesh.add_surface_from_arrays(Mesh.PRIMITIVE_TRIANGLES, arrays)
	var mi := MeshInstance3D.new()
	mi.mesh = mesh
	mi.position = Vector3(c.x * chunk_size, 0.0, c.y * chunk_size)
	add_child(mi)
	_loaded[c] = mi
```

## Seeded generator in C# (fill an Image from noise)
```csharp
using Godot;

public partial class NoiseMapBaker : Node
{
    [Export] public int Seed { get; set; } = 1337;
    [Export] public Vector2I Size { get; set; } = new(256, 256);

    public ImageTexture Bake()
    {
        var noise = new FastNoiseLite
        {
            Seed = Seed,
            NoiseType = FastNoiseLite.NoiseTypeEnum.SimplexSmooth,
            Frequency = 0.01f,
            FractalOctaves = 5,
        };
        var rng = new RandomNumberGenerator { Seed = (ulong)Seed };
        Image img = Image.CreateEmpty(Size.X, Size.Y, false, Image.Format.Rgb8);
        for (int y = 0; y < Size.Y; y++)
        {
            for (int x = 0; x < Size.X; x++)
            {
                float h = (noise.GetNoise2D(x, y) + 1f) * 0.5f;
                float jitter = rng.RandfRange(-0.02f, 0.02f);
                img.SetPixel(x, y, new Color(h + jitter, h, h));
            }
        }
        return ImageTexture.CreateFromImage(img);
    }
}
```
