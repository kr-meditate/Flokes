extends Sprite2D
## 캐릭터 모양의 그림자를 가장 영향이 큰 빛의 반대쪽으로 드리운다.
##
## "shadow_lights" 그룹에 든 PointLight2D만 본다 (플레이어가 들고 다니는 빛은 제외).
## 빛에 가까우면 짧고 진하게, 멀어지면 길고 옅게. 닿는 빛이 없으면 숨긴다.
## 이 노드는 발끝(부모 원점)에 두고, 텍스처는 세로로 뒤집어 아래(+y)로 뻗게 둔다.

## 그림자가 가장 진할 때의 불투명도
@export var max_alpha: float = 0.6
## 빛 바로 옆에서의 그림자 길이 배율
@export var min_length: float = 0.35
## 빛이 닿는 끝에서의 그림자 길이 배율
@export var max_length: float = 1.1
## 빛 반경 = 텍스처 크기 * texture_scale / 2 에 곱하는 값
@export var reach_scale: float = 1.0


func _process(_delta: float) -> void:
	var best_light: PointLight2D = null
	var best_weight := 0.0
	var best_ratio := 1.0
	for node in get_tree().get_nodes_in_group(&"shadow_lights"):
		var light := node as PointLight2D
		if light == null or not light.enabled or light.texture == null:
			continue
		var radius := light.texture.get_width() * light.texture_scale * 0.5 * reach_scale
		var ratio := global_position.distance_to(light.global_position) / radius
		if ratio >= 1.0:
			continue
		var weight := light.energy * (1.0 - ratio)
		if weight > best_weight:
			best_weight = weight
			best_light = light
			best_ratio = ratio

	if best_light == null:
		visible = false
		return
	visible = true
	var away := global_position - best_light.global_position
	if away.length() < 0.5:
		away = Vector2.DOWN
	rotation = away.angle() - PI / 2.0
	scale = Vector2(1.0, lerpf(min_length, max_length, best_ratio))
	modulate = Color(0, 0, 0, max_alpha * clampf(best_weight * 2.5, 0.0, 1.0))
