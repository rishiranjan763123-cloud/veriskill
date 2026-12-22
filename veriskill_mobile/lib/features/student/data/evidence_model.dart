class Evidence {
  const Evidence(this.skill, this.title, this.link);
  final String skill, title, link;
  Map<String, dynamic> toJson() => {'skill': skill, 'title': title, 'link': link};
}
