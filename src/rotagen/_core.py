import pandas as pd
from copy import deepcopy
from datetime import datetime, timedelta


class Task:
    def __init__(
        self,
        name,
        leaders,
        book,
        start_date,
        interval,
        n_times,
        start_chapter: int = 1,
        skips: list[dict] | None = None,
    ):
        self.name = name
        self.leaders = leaders
        self.book = book
        self.start_date = start_date
        self.interval = interval
        self.n_times = n_times
        self.start_chapter = start_chapter
        self.skips = skips

    def __str__(self):
        return self.gen().to_string(index=False)

    def __repr__(self):
        return self.__str__()

    def _gen(self):
        start_date = datetime.strptime(self.start_date, "%Y-%m-%d")
        rota = []

        for i in range(self.n_times):
            date = start_date + timedelta(days=i * self.interval)
            leader = self.leaders[i % len(self.leaders)]

            if self.book is None:
                content = self.name
            else:
                content = f"{self.book}: {self.start_chapter + i}"
            rota.append({"日期": date, "任务": content, "带领人": leader})

        return pd.DataFrame(rota, columns=["日期", "任务", "带领人"])

    def _skip(self, df_rota):
        if self.skips is None:
            return df_rota
        skips = deepcopy(self.skips)
        for skip in skips:
            date = datetime.strptime(skip["date"], "%Y-%m-%d")
            target = skip["target"]
            match skip["rule"]:
                case "skip":
                    if target == "date":
                        df_rota = Task._skip_date(df_rota, date)
                    elif target == "leader":
                        df_rota = self._skip_leader(df_rota, date)
                case "swap":
                    df_rota = self._swap(df_rota, date, target)
                case "change":
                    df_rota = self._change(df_rota, date, target)
        return df_rota

    def _change(self, df_rota, date, target):
        # Find the row corresponding to the date
        idx = df_rota.index[df_rota["日期"] == date].tolist()[0]
        curr_leader = df_rota.loc[idx, "带领人"]
        df_rota.loc[idx, "带领人"] = target + f" (~~{curr_leader}~~)"
        return df_rota

    def _swap(self, df_rota, date, target):
        # Find the row corresponding to the date
        idx = df_rota.index[df_rota["日期"] == date].tolist()[0]
        df_rota_swap = df_rota[idx:]
        leaders = df_rota_swap["带领人"].tolist()
        target_idx = leaders.index(target)
        curr_leader = leaders[0]
        target_leader = leaders[target_idx]
        # Swap leaders
        leaders[0] = target_leader + f"(<--> {curr_leader})"
        leaders[target_idx] = curr_leader + f"(<--> {target_leader})"
        df_rota_swap["带领人"] = leaders
        df_rota.update(df_rota_swap)
        return df_rota

    def _skip_leader(self, df_rota, date):
        # Find the row corresponding to the date
        idx = df_rota.index[df_rota["日期"] == date].tolist()[0]

        leaders = df_rota["带领人"].tolist()
        new_index = (self.leaders.index(leaders[-1]) + 1) % len(self.leaders)
        new_leader = self.leaders[new_index]
        curr_leader = leaders[idx]
        leaders.pop(idx)
        leaders.append(new_leader)
        df_rota["带领人"] = leaders
        df_rota.loc[idx, "带领人"] += f" (~~{curr_leader}~~)"

        return df_rota

    @staticmethod
    def _skip_date(df_rota, date, task=None, leader=None):
        # Find the row corresponding to the date
        idx = df_rota.index[df_rota["日期"] == date].tolist()[0]

        # Shift content and leaders down from this date
        tasks_to_shift = df_rota[idx:-1]["任务"].tolist()
        leaders_to_shift = df_rota[idx:-1]["带领人"].tolist()

        # Set current row to None
        df_rota.loc[idx, "任务"] = task if task else "休息"
        df_rota.loc[idx, "带领人"] = leader if leader else "无"

        # Assign shifted values
        df_rota.loc[idx + 1 :, "任务"] = tasks_to_shift
        df_rota.loc[idx + 1 :, "带领人"] = leaders_to_shift
        return df_rota

    def gen(self):
        df_rota = self._gen()
        return self._skip(df_rota)


class Rota:
    def __init__(self, tasks: list[Task], skips: list[dict] | None = None, weekday: int | None = None):
        self.tasks = tasks
        self.skips = skips
        self.weekday = weekday
    
    @staticmethod
    def _fill_weekday(df, weekday):
        min_date = df["日期"].min()
        max_date = df["日期"].max()
        all_dates = pd.date_range(min_date, max_date)
        target_dates = [d for d in all_dates if d.weekday() == weekday]
        missing_dates = [d for d in target_dates if d not in set(df["日期"])]
        
        if missing_dates:
            missing_df = pd.DataFrame({"日期": missing_dates})
            missing_df["任务"] = "TBC"
            missing_df["带领人"] = "无"
            df = pd.concat([df, missing_df], ignore_index=True)
            df = df.sort_values("日期").reset_index(drop=True)
        return df

    def gen(self):
        df_rota = pd.DataFrame()
        for task in self.tasks:
            df_task = task.gen()
            df_rota = pd.concat([df_rota, df_task], ignore_index=True)
        df_rota.sort_values("日期", inplace=True, ignore_index=True)
        if self.weekday is not None:
            df_rota = self._fill_weekday(df_rota, self.weekday)
        if self.skips is not None:
            for skip in self.skips:
                date = datetime.strptime(skip["date"], "%Y-%m-%d")
                task = skip.get("task")
                leader = skip.get("leader")
                df_rota = Task._skip_date(df_rota, date, task=task, leader=leader)
        return df_rota
