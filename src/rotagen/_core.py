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
        revisions: list[dict] | None = None,
    ):
        self.name = name
        self.leaders = leaders
        self.book = book
        self.start_date = start_date
        self.interval = interval
        self.n_times = n_times
        self.start_chapter = start_chapter
        self.revisions = revisions

    def __str__(self):
        return self.gen().to_string(index=False)

    def __repr__(self):
        return self.__str__()

    def gen(self):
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


class Rota:
    def __init__(self, tasks: list[Task], revisions: list[dict] | None = None, weekday: int | None = None):
        self.tasks = tasks
        self.revisions = revisions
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
    
    @staticmethod
    def _revise(df_rota, revisions):
        if revisions is None:
            return df_rota
        revisions = deepcopy(revisions)
        for rev in revisions:
            date = datetime.strptime(rev["date"], "%Y-%m-%d")
            target = rev["target"]
            match rev["rule"]:
                case "skip":
                    if target == "date":
                        task = rev.get("task")
                        leader = rev.get("leader")
                        df_rota = Rota._skip_date(df_rota, date, task, leader)
                    elif target == "leader":
                        df_rota = Rota._skip_leader(df_rota, date)
                case "swap":
                    swap_with = rev.get("swap_with")
                    if target == "leader": 
                        df_rota = Rota._swap_leader(df_rota, date, swap_with)
                    if target == "date":
                        df_rota = Rota._swap_date(df_rota, date, swap_with)
                case "change":
                    df_rota = Rota._change(df_rota, date, target)
        return df_rota

    @staticmethod
    def _change(df_rota, date, target):
        # Find the row corresponding to the date
        idx = df_rota.index[df_rota["日期"] == date].tolist()[0]
        curr_leader = df_rota.loc[idx, "带领人"]
        df_rota.loc[idx, "带领人"] = target + f" (~~{curr_leader}~~)"
        return df_rota

    @staticmethod
    def _swap_date(df_rota, date, swap_date):
        """Swap the tasks and leaders of two dates."""
        if isinstance(swap_date, str):
            swap_date = datetime.strptime(swap_date, "%Y-%m-%d")

        idx1 = df_rota.index[df_rota["日期"] == date].tolist()[0]
        idx2 = df_rota.index[df_rota["日期"] == swap_date].tolist()[0]

        task1, leader1 = df_rota.loc[idx1, "任务"], df_rota.loc[idx1, "带领人"]
        task2, leader2 = df_rota.loc[idx2, "任务"], df_rota.loc[idx2, "带领人"]

        df_rota.loc[idx1, "任务"] = f"{task2} (<--> {task1})"
        df_rota.loc[idx1, "带领人"] = f"{leader2} (<--> {leader1})"
        df_rota.loc[idx2, "任务"] = f"{task1} (<--> {task2})"
        df_rota.loc[idx2, "带领人"] = f"{leader1} (<--> {leader2})"
        
        return df_rota

    @staticmethod
    def _swap_leader(df_rota, date, swap_leader):
        # Find the row corresponding to the date
        idx = df_rota.index[df_rota["日期"] == date].tolist()[0]
        df_rota_swap = df_rota[idx:]
        leaders = df_rota_swap["带领人"].tolist()
        name_idx = leaders.index(swap_leader)
        curr_leader = leaders[0]
        # Swap leaders
        leaders[0] = swap_leader + f"(<--> {curr_leader})"
        leaders[name_idx] = curr_leader + f"(<--> {swap_leader})"
        df_rota_swap["带领人"] = leaders
        df_rota.update(df_rota_swap)
        return df_rota

    @staticmethod
    def _skip_leader(df_rota, date):
        # Find the row corresponding to the date
        idx = df_rota.index[df_rota["日期"] == date].tolist()[0]

        leaders = df_rota["带领人"].tolist()
        new_index = (leaders.index(leaders[-1]) + 1) % len(leaders)
        new_leader = leaders[new_index]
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
        df_rota = pd.DataFrame()
        return self._gen(df_rota, self.tasks, self.revisions)
    
    def _gen(self, df_rota, tasks, revisions):
        for task in tasks:
            df_task = task.gen()
            if not df_rota.empty:
                df_rota = df_rota[~df_rota["日期"].isin(df_task["日期"])]
            df_rota = pd.concat([df_rota, df_task], ignore_index=True)
        df_rota.sort_values("日期", inplace=True, ignore_index=True)
        if self.weekday is not None:
            df_rota = self._fill_weekday(df_rota, self.weekday)
        if revisions is not None:
            df_rota = self._revise(df_rota, revisions)
        return df_rota

    def add(self, df_rota, tasks, revisions=None):
        return self._gen(df_rota, tasks, revisions)
