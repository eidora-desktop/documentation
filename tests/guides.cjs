const navigation = require('../navigation.json');

const workspaces = navigation.flatMap(group => group.pages);
const guides = workspaces.flatMap(([url, title, topics = []]) => [[url, title], ...topics]);
const directLinks = workspaces.filter(([, , topics]) => !topics).length;

module.exports = { guides, workspaces, directLinks };
