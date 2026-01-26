import logging
import threading
import time

from openpi_client.runtime import agent as _agent   # 封装智能体(model)交互接口
from openpi_client.runtime import environment as _environment # 封装环境交互接口
from openpi_client.runtime import subscriber as _subscriber

"""
 外部传入 环境接口 、智能体接口、订阅器列表、运行最大频率、回合数、每回合最大步数，即可开始任务执行。
 1. 环境接口：提供观测、执行动作、判断终止
"""

class Runtime:
    """运行时主循环：协调环境、代理、订阅器的交互。"""

    def __init__(
        self,
        environment: _environment.Environment,
        agent: _agent.Agent,
        subscribers: list[_subscriber.Subscriber],
        max_hz: float = 0,
        num_episodes: int = 1,
        max_episode_steps: int = 0,
    ) -> None:
        # 环境：提供观测、执行动作、判断终止
        self._environment = environment
        # 代理：根据观测产生动作
        self._agent = agent
        # 订阅器：记录/可视化/保存数据等的ros订阅者
        self._subscribers = subscribers
        # 最高控制频率；0 表示不限制
        self._max_hz = max_hz
        # 运行回合数
        self._num_episodes = num_episodes
        # 每回合最大步数；0 表示不限制
        self._max_episode_steps = max_episode_steps

        # 回合状态
        self._in_episode = False
        self._episode_steps = 0

    def run(self) -> None:
        """主入口：按回合运行，直到完成或被终止。"""
        for _ in range(self._num_episodes):
            self._run_episode()
        # 所有回合结束后再 reset 一次，
        # 对真实机器人很重要：回到安全/初始位
        self._environment.reset()

    def run_in_new_thread(self) -> threading.Thread:
        """在新线程中运行主循环。"""
        thread = threading.Thread(target=self.run)
        thread.start()
        return thread

    def mark_episode_complete(self) -> None:
        """外部调用：标记回合结束。"""
        self._in_episode = False

    def _run_episode(self) -> None:
        """运行单个回合。"""
        logging.info("Starting episode...")
        self._environment.reset()
        self._agent.reset()
        for subscriber in self._subscribers:
            subscriber.on_episode_start()

        self._in_episode = True # 置位，开始本次episode
        self._episode_steps = 0

        # 控制频率：每步目标时间间隔
        step_time = 1 / self._max_hz if self._max_hz > 0 else 0
        last_step_time = time.time()

        """in_episode标志位,判断本次episode是否执行完"""
        while self._in_episode:
            self._step()
            self._episode_steps += 1

            # 维持 max_hz：如果跑得太快就 sleep
            now = time.time()
            dt = now - last_step_time
            if dt < step_time: # 执行完当前step还有剩余时间就sleep
                time.sleep(step_time - dt)
                last_step_time = time.time()
            else:
                last_step_time = now

        logging.info("Episode completed.")
        for subscriber in self._subscribers:
            subscriber.on_episode_end()

    def _step(self) -> None:
        """单步：观测 -> 推理动作 -> 执行动作 -> 通知订阅器 -> 终止判断。"""
        observation = self._environment.get_observation()
        action = self._agent.get_action(observation)
        self._environment.apply_action(action)

        for subscriber in self._subscribers:
            subscriber.on_step(observation, action)

        # 环境终止 或 达到最大步数
        if self._environment.is_episode_complete() or (
            self._max_episode_steps > 0 and self._episode_steps >= self._max_episode_steps
        ):
            self.mark_episode_complete()
