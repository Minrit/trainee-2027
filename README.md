# 管培生训前学习（技术篇）

- 课程页：<https://minrit.github.io/trainee-2027/>
- 交作业：<https://github.com/Minrit/trainee-2027/issues/new?template=submit.yml>
- 交作业情况：<https://minrit.github.io/trainee-2027/progress.html>
- 作业模板：<https://github.com/Minrit/trainee-homework-template>

## 给老师：怎么批作业

1. 打开 [交作业情况](https://minrit.github.io/trainee-2027/progress.html)，每格点进去就是那次提交；也可以看 [全部提交](https://github.com/Minrit/trainee-2027/issues?q=is%3Aopen+label%3A%E4%BD%9C%E4%B8%9A)。
2. 看作业链接，在提交下面留言写评语或分数。
3. 看完点「Close issue」，交作业情况页上这一格会变成「已看」。

每条提交进来后，`.github/workflows/submissions.yml` 会给它打「第01周」这类标签、把标题改成「第 N 周 · 姓名」，并回一条「收到」（迟交、链接不对会写明）。按周批作业时用标签筛选即可。

交作业情况页在浏览器里直接读这个仓库带「作业」标签的 issue，解析表单里的姓名、周次和链接，不依赖上面的工作流。
周次和截止日写在三处，改的时候一起改：`.github/ISSUE_TEMPLATE/submit.yml`、`docs/progress.html`、`scripts/submissions.py`。
