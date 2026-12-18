extends CharacterBody2D
## 탑다운(위에서 내려다보는) 2D 플레이어의 기본 이동.
##
## 중력 없이 상하좌우와 대각선, 8방향으로 움직인다.
## 대각선은 정규화해서 직선과 같은 속도로 움직인다.
## 충돌과 벽 미끄러짐은 move_and_slide()가 처리한다.
## 모든 수치는 인스펙터에서 바로 조정할 수 있다.

@export_group("이동")
## 최대 이동 속도 (px/s)
@export var move_speed: float = 120.0
## 입력 방향으로 가속하는 정도 (px/s²). 클수록 즉각적으로 출발한다
@export var acceleration: float = 1200.0
## 입력이 없을 때 감속하는 정도 (px/s²). 클수록 즉시 멈춘다
@export var friction: float = 1600.0

@export_group("입력 액션")
@export var action_left: StringName = &"move_left"
@export var action_right: StringName = &"move_right"
@export var action_up: StringName = &"move_up"
@export var action_down: StringName = &"move_down"

## 마지막으로 바라본 방향 (8방향 단위 벡터). 나중에 애니메이션 방향을 고를 때 쓴다.
var facing: Vector2 = Vector2.DOWN


func _ready() -> void:
	motion_mode = CharacterBody2D.MOTION_MODE_FLOATING
	_ensure_default_input_actions()


func _physics_process(delta: float) -> void:
	var input_dir: Vector2 = Input.get_vector(action_left, action_right, action_up, action_down)
	if input_dir != Vector2.ZERO:
		input_dir = input_dir.normalized()
		facing = input_dir
		velocity = velocity.move_toward(input_dir * move_speed, acceleration * delta)
	else:
		velocity = velocity.move_toward(Vector2.ZERO, friction * delta)
	move_and_slide()


## 프로젝트 설정(Input Map)에 액션이 없을 때만 기본 키(WASD, 방향키)를 등록한다.
## Input Map에서 직접 키를 지정하면 그 설정이 우선한다.
func _ensure_default_input_actions() -> void:
	var defaults: Dictionary = {
		action_left: [KEY_A, KEY_LEFT],
		action_right: [KEY_D, KEY_RIGHT],
		action_up: [KEY_W, KEY_UP],
		action_down: [KEY_S, KEY_DOWN],
	}
	for action: StringName in defaults:
		if InputMap.has_action(action):
			continue
		InputMap.add_action(action)
		for keycode: Key in defaults[action]:
			var event := InputEventKey.new()
			event.physical_keycode = keycode
			InputMap.action_add_event(action, event)
