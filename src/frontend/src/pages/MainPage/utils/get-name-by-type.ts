export const getNameByType = (type: string) => {
  switch (type) {
    case "all":
      return "组件或工作流";
    case "component":
      return "组件";
    default:
      return "工作流";
  }
};
