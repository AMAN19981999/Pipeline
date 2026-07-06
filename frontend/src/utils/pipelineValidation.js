export function validatePipelineDraft({ name, tasks, dependencies }) {
  const errors = {};

  if (!name.trim()) {
    errors.name = "Pipeline name is required.";
  }

  const normalizedTaskNames = tasks.map((task) => task.name.trim()).filter(Boolean);
  if (normalizedTaskNames.length !== tasks.length) {
    errors.tasks = "Every task needs a name.";
  }

  const duplicateNames = normalizedTaskNames.filter(
    (taskName, index) => normalizedTaskNames.indexOf(taskName) !== index,
  );
  if (duplicateNames.length > 0) {
    errors.tasks = `Duplicate task names: ${[...new Set(duplicateNames)].join(", ")}.`;
  }

  const invalidDurations = tasks.some((task) => Number(task.estimated_duration) < 0);
  if (invalidDurations) {
    errors.tasks = "Estimated duration cannot be negative.";
  }

  const knownTasks = new Set(normalizedTaskNames);
  const invalidDependency = dependencies.find(
    (dependency) =>
      !dependency.task ||
      !dependency.depends_on ||
      dependency.task === dependency.depends_on ||
      !knownTasks.has(dependency.task) ||
      !knownTasks.has(dependency.depends_on),
  );
  if (invalidDependency) {
    errors.dependencies = "Dependencies must use two different known tasks.";
  }

  if (!errors.dependencies && hasCycle(normalizedTaskNames, dependencies)) {
    errors.dependencies = "Dependencies cannot contain a cycle.";
  }

  return errors;
}

export function hasCycle(taskNames, dependencies) {
  const dependencyMap = new Map(taskNames.map((taskName) => [taskName, new Set()]));
  const dependentMap = new Map(taskNames.map((taskName) => [taskName, new Set()]));

  dependencies.forEach((dependency) => {
    if (!dependency.task || !dependency.depends_on) {
      return;
    }
    dependencyMap.get(dependency.task)?.add(dependency.depends_on);
    dependentMap.get(dependency.depends_on)?.add(dependency.task);
  });

  const inDegree = new Map(taskNames.map((taskName) => [taskName, dependencyMap.get(taskName).size]));
  const queue = taskNames.filter((taskName) => inDegree.get(taskName) === 0);
  let visited = 0;

  while (queue.length > 0) {
    const taskName = queue.shift();
    visited += 1;
    dependentMap.get(taskName).forEach((dependentName) => {
      inDegree.set(dependentName, inDegree.get(dependentName) - 1);
      if (inDegree.get(dependentName) === 0) {
        queue.push(dependentName);
      }
    });
  }

  return visited !== taskNames.length;
}
