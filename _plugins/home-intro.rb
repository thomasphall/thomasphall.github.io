# frozen_string_literal: true

# Chirpy's home layout renders the paginated feed but skips the index page body.
Jekyll::Hooks.register :site, :post_read do |site|
  home = site.layouts.fetch('home')
  home.content.sub!('<!-- categories -->', '{% include read-time.html content=post.content prompt=true lang=lang %} &nbsp;')
  home.content.gsub!('<h1 class="card-title', '<h2 class="card-title')
  home.content.gsub!('</h1>', '</h2>')
  home.content = <<~LIQUID + home.content
    {% if paginator.page == 1 %}
      {{ content }}
    {% else %}
      <h1 class="th-label">Articles · Page {{ paginator.page }}</h1>
    {% endif %}
  LIQUID
  post = site.layouts.fetch('post')
  post.content.sub!('{{ content }}', '{% include field-notes.html %}{{ content }}{% include youtube-short.html %}{% include next-guide.html %}')
end
