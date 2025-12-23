"""
游戏化模块 - 实现XP系统、怪物战斗、等级系统等游戏化机制

用户通过学习获得经验值，与虚拟怪物战斗，升级系统等
"""

import random
import math
from typing import Dict, List, Optional, Tuple, Any
from dataclasses import dataclass
from datetime import datetime
from data_manager import data_manager


@dataclass
class Monster:
    """怪物数据类"""
    id: int
    name: str
    level: int
    health: int
    max_health: int
    attack_power: int
    xp_reward: int
    defeated: bool = False
    defeated_at: Optional[datetime] = None

    def take_damage(self, damage: int) -> bool:
        """
        承受伤害

        Args:
            damage: 伤害值

        Returns:
            是否死亡
        """
        self.health = max(0, self.health - damage)
        return self.health == 0

    def is_alive(self) -> bool:
        """检查怪物是否还活着"""
        return self.health > 0


@dataclass
class Player:
    """玩家数据类"""
    id: int
    username: str
    level: int
    total_xp: int
    current_streak: int
    longest_streak: int

    @property
    def xp_for_next_level(self) -> int:
        """计算升到下一级需要的经验值"""
        return self.level * 100 + (self.level - 1) * 50

    @property
    def xp_progress(self) -> float:
        """当前等级的经验值进度（0-1）"""
        current_level_xp = self._xp_for_level(self.level - 1)
        next_level_xp = self._xp_for_level(self.level)
        return (self.total_xp - current_level_xp) / (next_level_xp - current_level_xp)

    def _xp_for_level(self, level: int) -> int:
        """计算指定等级需要的总经验值"""
        if level <= 0:
            return 0
        return level * 100 + (level - 1) * 50

    def can_level_up(self) -> bool:
        """检查是否可以升级"""
        return self.total_xp >= self.xp_for_next_level

    def level_up(self) -> bool:
        """执行升级"""
        if self.can_level_up():
            self.level += 1
            return True
        return False


class GamificationEngine:
    """
    游戏化引擎 - 管理所有游戏化逻辑
    """

    # 怪物模板
    MONSTER_TEMPLATES = [
        {"name": "懒惰虫", "base_health": 50, "base_attack": 5, "xp_base": 25},
        {"name": "分心怪", "base_health": 75, "base_attack": 8, "xp_base": 40},
        {"name": "拖延兽", "base_health": 100, "base_attack": 10, "xp_base": 60},
        {"name": "困难龙", "base_health": 150, "base_attack": 15, "xp_base": 100},
        {"name": "挑战巨人", "base_health": 200, "base_attack": 20, "xp_base": 150},
        {"name": "知识守护者", "base_health": 250, "base_attack": 25, "xp_base": 200},
        {"name": "智慧之王", "base_health": 300, "base_attack": 30, "xp_base": 250},
    ]

    # XP奖励规则
    XP_REWARDS = {
        "study_minute": 1,      # 每学习1分钟获得1XP
        "session_complete": 10,  # 完成学习会话额外奖励
        "goal_achieved": 50,     # 达成学习目标奖励
        "streak_bonus": 5,       # 连续学习天数奖励（每天）
        "monster_defeated": 25,  # 击败怪物额外奖励
        "level_up": 100,         # 升级奖励
    }

    def __init__(self):
        """初始化游戏化引擎"""
        self.player = None
        self.current_monster = None

    def load_player(self, username: str) -> Player:
        """
        加载玩家数据

        Args:
            username: 用户名

        Returns:
            Player对象
        """
        user_data = data_manager.get_user(username)
        if not user_data:
            raise ValueError(f"用户 {username} 不存在")

        self.player = Player(
            id=user_data['id'],
            username=user_data['username'],
            level=user_data['level'],
            total_xp=user_data['total_xp'],
            current_streak=user_data['current_streak'],
            longest_streak=user_data['longest_streak']
        )

        return self.player

    def calculate_study_xp(self, minutes: int, subject: str = "",
                          session_complete: bool = True) -> int:
        """
        计算学习获得的经验值

        Args:
            minutes: 学习时长（分钟）
            subject: 学习科目
            session_complete: 是否完成整个会话

        Returns:
            获得的经验值
        """
        base_xp = minutes * self.XP_REWARDS["study_minute"]

        # 会话完成奖励
        if session_complete:
            base_xp += self.XP_REWARDS["session_complete"]

        # 科目奖励倍数
        subject_multipliers = {
            "数学": 1.2,
            "编程": 1.3,
            "英语": 1.1,
            "物理": 1.2,
            "化学": 1.2,
            "历史": 1.0,
            "文学": 1.0,
        }

        multiplier = subject_multipliers.get(subject, 1.0)
        xp_earned = int(base_xp * multiplier)

        # 等级奖励倍数
        level_multiplier = 1.0 + (self.player.level - 1) * 0.05
        xp_earned = int(xp_earned * level_multiplier)

        return xp_earned

    def award_xp(self, xp_amount: int, reason: str = "") -> Tuple[bool, int]:
        """
        奖励经验值

        Args:
            xp_amount: 经验值数量
            reason: 奖励原因

        Returns:
            (是否升级, 新等级)
        """
        if not self.player:
            raise ValueError("玩家未加载")

        old_level = self.player.level
        self.player.total_xp += xp_amount

        # 检查升级
        leveled_up = False
        while self.player.can_level_up():
            self.player.level_up()
            leveled_up = True
            # 升级额外奖励
            self.player.total_xp += self.XP_REWARDS["level_up"]

        # 保存到数据库
        data_manager.update_user_stats(
            self.player.id,
            xp_gained=xp_amount,
            level=self.player.level
        )

        return leveled_up, self.player.level

    def generate_monster(self, player_level: int) -> Monster:
        """
        根据玩家等级生成怪物

        Args:
            player_level: 玩家等级

        Returns:
            Monster对象
        """
        # 选择怪物模板
        template_index = min(player_level - 1, len(self.MONSTER_TEMPLATES) - 1)
        template = self.MONSTER_TEMPLATES[template_index]

        # 根据等级调整属性
        level_multiplier = 1.0 + (player_level - 1) * 0.2

        monster = Monster(
            id=random.randint(1000, 9999),
            name=template["name"],
            level=player_level,
            health=int(template["base_health"] * level_multiplier),
            max_health=int(template["base_health"] * level_multiplier),
            attack_power=int(template["base_attack"] * level_multiplier),
            xp_reward=int(template["xp_base"] * level_multiplier)
        )

        self.current_monster = monster
        return monster

    def calculate_battle_damage(self, study_minutes: int, player_level: int) -> int:
        """
        计算战斗伤害（基于学习时间）

        Args:
            study_minutes: 学习时长（分钟）
            player_level: 玩家等级

        Returns:
            造成的伤害值
        """
        base_damage = study_minutes * 2  # 每分钟学习造成2点伤害

        # 等级加成
        level_bonus = player_level * 5

        # 随机波动 (±20%)
        random_factor = random.uniform(0.8, 1.2)

        damage = int((base_damage + level_bonus) * random_factor)
        return max(1, damage)  # 至少1点伤害

    def battle_monster(self, damage: int) -> Dict[str, Any]:
        """
        与怪物战斗

        Args:
            damage: 玩家造成的伤害

        Returns:
            战斗结果字典
        """
        if not self.current_monster:
            raise ValueError("没有可战斗的怪物")

        if not self.current_monster.is_alive():
            raise ValueError("怪物已经死亡")

        # 怪物承受伤害
        killed = self.current_monster.take_damage(damage)

        result = {
            "damage_dealt": damage,
            "monster_health_remaining": self.current_monster.health,
            "monster_killed": killed,
            "xp_gained": 0,
            "level_up": False,
            "new_level": self.player.level
        }

        if killed:
            # 怪物死亡，获得奖励
            xp_reward = self.current_monster.xp_reward + self.XP_REWARDS["monster_defeated"]
            result["xp_gained"] = xp_reward

            # 奖励XP
            level_up, new_level = self.award_xp(xp_reward, "击败怪物")
            result["level_up"] = level_up
            result["new_level"] = new_level

            # 记录战斗
            self._record_battle(True, damage, xp_reward)

            # 清除当前怪物
            self.current_monster.defeated = True
            self.current_monster.defeated_at = datetime.now()
            self.current_monster = None
        else:
            # 怪物反击
            monster_damage = random.randint(
                self.current_monster.attack_power // 2,
                self.current_monster.attack_power
            )
            result["monster_damage"] = monster_damage

            # 记录战斗（失败）
            self._record_battle(False, damage, 0)

        return result

    def _record_battle(self, victory: bool, damage_dealt: int, xp_gained: int):
        """记录战斗结果（暂时存储在内存中，未来可扩展到数据库）"""
        # TODO: 实现战斗记录保存到数据库
        pass

    def get_encouragement_message(self, xp_earned: int, leveled_up: bool = False) -> str:
        """
        根据学习表现生成鼓励信息

        Args:
            xp_earned: 获得的经验值
            leveled_up: 是否升级

        Returns:
            鼓励消息
        """
        messages = []

        if leveled_up:
            messages.append("🎉 恭喜升级！你的学习能力又提升了一个等级！")
            messages.append("🌟 你正在成为学习大师，继续保持！")
        elif xp_earned >= 100:
            messages.append("🔥 太棒了！今天的表现非常出色！")
        elif xp_earned >= 50:
            messages.append("💪 干得不错！继续努力，你会越来越强的！")
        elif xp_earned >= 25:
            messages.append("👍 好的开始！保持这个节奏！")
        else:
            messages.append("🌱 每一点进步都很重要，继续学习吧！")

        # 添加随机鼓励语
        extra_messages = [
            "记住：进步比完美更重要。",
            "你今天已经比昨天更优秀了！",
            "学习是一场马拉松，耐心是最重要的。",
            "每一个伟大的成就都始于小小的行动。",
            "你正在书写自己的成功故事。",
        ]

        if random.random() < 0.3:  # 30%概率添加额外消息
            messages.append(random.choice(extra_messages))

        return " ".join(messages)

    def get_progress_summary(self) -> Dict[str, Any]:
        """
        获取玩家进度摘要

        Returns:
            进度摘要字典
        """
        if not self.player:
            raise ValueError("玩家未加载")

        return {
            "username": self.player.username,
            "level": self.player.level,
            "total_xp": self.player.total_xp,
            "xp_progress": self.player.xp_progress,
            "xp_for_next_level": self.player.xp_for_next_level,
            "current_streak": self.player.current_streak,
            "longest_streak": self.player.longest_streak,
            "can_level_up": self.player.can_level_up()
        }

    def get_available_monsters(self) -> List[Dict[str, Any]]:
        """
        获取可挑战的怪物列表

        Returns:
            怪物列表
        """
        monsters = []
        player_level = self.player.level if self.player else 1

        for i, template in enumerate(self.MONSTER_TEMPLATES):
            if i <= player_level:  # 只显示玩家等级能挑战的怪物
                level_multiplier = 1.0 + (player_level - 1) * 0.2
                monster = {
                    "name": template["name"],
                    "level": player_level,
                    "health": int(template["base_health"] * level_multiplier),
                    "attack_power": int(template["base_attack"] * level_multiplier),
                    "xp_reward": int(template["xp_base"] * level_multiplier + self.XP_REWARDS["monster_defeated"])
                }
                monsters.append(monster)

        return monsters

    def award_streak_bonus(self, streak_days: int):
        """
        奖励连续学习奖金

        Args:
            streak_days: 连续学习天数
        """
        if streak_days > 0:
            bonus_xp = streak_days * self.XP_REWARDS["streak_bonus"]
            self.award_xp(bonus_xp, f"连续学习{streak_days}天奖励")

    def award_goal_achievement(self, goal_difficulty: str = "normal"):
        """
        奖励达成学习目标

        Args:
            goal_difficulty: 目标难度 (easy, normal, hard)
        """
        difficulty_multipliers = {
            "easy": 1.0,
            "normal": 1.5,
            "hard": 2.0
        }

        multiplier = difficulty_multipliers.get(goal_difficulty, 1.0)
        xp_reward = int(self.XP_REWARDS["goal_achieved"] * multiplier)

        self.award_xp(xp_reward, f"达成{goal_difficulty}难度目标")


# 全局游戏化引擎实例
gamification_engine = GamificationEngine()


def calculate_xp_for_session(minutes: int, subject: str = "", player_level: int = 1) -> int:
    """
    便捷函数：计算学习会话的XP奖励

    Args:
        minutes: 学习时长（分钟）
        subject: 学习科目
        player_level: 玩家等级

    Returns:
        经验值奖励
    """
    return gamification_engine.calculate_study_xp(minutes, subject)


def get_random_encouragement() -> str:
    """
    获取随机的鼓励消息

    Returns:
        鼓励消息
    """
    messages = [
        "坚持就是胜利！",
        "你正在变得更强大！",
        "每一个努力都值得尊敬！",
        "学习让你与众不同！",
        "你的未来因为今天的努力而改变！",
        "保持专注，你会看到奇迹！",
        "学习是最好的投资！",
        "你正在书写自己的传奇！",
    ]
    return random.choice(messages)


if __name__ == "__main__":
    # 测试代码
    try:
        # 创建测试用户
        user_id = data_manager.create_user("gamer_test")

        # 加载玩家
        player = gamification_engine.load_player("gamer_test")
        print(f"加载玩家: {player.username}, 等级: {player.level}, XP: {player.total_xp}")

        # 测试XP计算
        xp = gamification_engine.calculate_study_xp(30, "编程")
        print(f"30分钟编程学习获得XP: {xp}")

        # 奖励XP
        leveled_up, new_level = gamification_engine.award_xp(xp, "学习奖励")
        print(f"XP奖励后 - 升级: {leveled_up}, 新等级: {new_level}, 总XP: {gamification_engine.player.total_xp}")

        # 生成怪物
        monster = gamification_engine.generate_monster(player.level)
        print(f"生成怪物: {monster.name}, 等级: {monster.level}, 生命: {monster.health}")

        # 战斗测试
        damage = gamification_engine.calculate_battle_damage(30, player.level)
        print(f"战斗伤害: {damage}")

        battle_result = gamification_engine.battle_monster(damage)
        print(f"战斗结果: {battle_result}")

        # 获取鼓励消息
        message = gamification_engine.get_encouragement_message(xp, leveled_up)
        print(f"鼓励消息: {message}")

        # 获取进度摘要
        progress = gamification_engine.get_progress_summary()
        print(f"进度摘要: {progress}")

        print("游戏化模块测试完成！")

    except Exception as e:
        print(f"测试过程中出现错误: {e}")
        import traceback
        traceback.print_exc()
