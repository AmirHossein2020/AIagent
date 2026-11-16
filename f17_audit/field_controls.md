| Domain | Resource | Field | Type | Add control | Edit control |
| --- | --- | --- | --- | --- | --- |
| restaurant | category | name | str | text-instead-of-None | text-instead-of-None |
| restaurant | menu_item | name | str | text-instead-of-None | text-instead-of-None |
| restaurant | menu_item | price | decimal | number-without-step | number-without-step |
| restaurant | menu_item | category | int (fk) | fk-raw-id-input | fk-other |
| restaurant | menu_item | available | bool | checkbox-ok | checkbox-ok |
| restaurant | customer | name | str | text-instead-of-None | text-instead-of-None |
| restaurant | customer | phone | str | text-instead-of-None | text-instead-of-None |
| restaurant | order | customer | int (fk) | fk-raw-id-input | fk-other |
| restaurant | order | status | str | choices-select | choices-input-text |
| restaurant | order | placed_at | datetime | datetime-local-ok | text-instead-of-datetime-local |
| restaurant | order_item | order | int (fk) | fk-raw-id-input | fk-other |
| restaurant | order_item | menu_item | int (fk) | fk-raw-id-input | fk-other |
| restaurant | order_item | quantity | int | number-without-step | number-without-step |
| restaurant | order_item | unit_price | decimal | number-without-step | number-without-step |
| inventory | product | sku | str | text-instead-of-None | text-instead-of-None |
| inventory | product | price | decimal | number-without-step | number-without-step |
| inventory | product | quantity | int | number-without-step | number-without-step |
| inventory | supplier | name | str | text-instead-of-None | text-instead-of-None |
| inventory | stock_movement | product | int (fk) | fk-raw-id-input | fk-other |
| inventory | stock_movement | supplier | int (fk) | fk-raw-id-input | fk-other |
| inventory | stock_movement | quantity | int | number-without-step | number-without-step |
| inventory | stock_movement | timestamp | datetime | datetime-local-ok | text-instead-of-datetime-local |
| appointment | customer | name | str | text-instead-of-None | text-instead-of-None |
| appointment | customer | email | str | text-instead-of-None | text-instead-of-None |
| appointment | customer | phone | str | text-instead-of-None | text-instead-of-None |
| appointment | service | name | str | text-instead-of-None | text-instead-of-None |
| appointment | service | duration_minutes | int | number-without-step | number-without-step |
| appointment | service | price | decimal | number-without-step | number-without-step |
| appointment | staff_member | name | str | text-instead-of-None | text-instead-of-None |
| appointment | staff_member | email | str | text-instead-of-None | text-instead-of-None |
| appointment | appointment | customer | int (fk) | fk-raw-id-input | fk-other |
| appointment | appointment | service | int (fk) | fk-raw-id-input | fk-other |
| appointment | appointment | staff_member | int (fk) | fk-raw-id-input | fk-other |
| appointment | appointment | starts_at | datetime | datetime-local-ok | text-instead-of-datetime-local |
| appointment | appointment | ends_at | datetime | datetime-local-ok | text-instead-of-datetime-local |
| appointment | appointment | status | str | choices-select | choices-input-text |
| appointment | appointment | notes | text | textarea-text-for-text | text-instead-of-textarea |
| expense | category | name | str | text-instead-of-None | text-instead-of-None |
| expense | payment_method | name | str | text-instead-of-None | text-instead-of-None |
| expense | payment_method | details | text | textarea-text-for-text | text-instead-of-textarea |
| expense | expense | description | str | text-instead-of-None | text-instead-of-None |
| expense | expense | amount | decimal | number-without-step | number-without-step |
| expense | expense | spent_on | date | date-ok | date-ok |
| expense | expense | category | int (fk) | fk-raw-id-input | fk-other |
| expense | expense | payment_method | int (fk) | fk-raw-id-input | fk-other |
| library | author | name | str | text-instead-of-None | text-instead-of-None |
| library | author | bio | text | textarea-text-for-text | text-instead-of-textarea |
| library | book | title | str | text-instead-of-None | text-instead-of-None |
| library | book | isbn | str | text-instead-of-None | text-instead-of-None |
| library | book | published_year | int | number-without-step | number-without-step |
| library | book | authors | int (m2m) | m2m-raw-ids-input | missing |
| library | member | name | str | text-instead-of-None | text-instead-of-None |
| library | member | email | str | text-instead-of-None | text-instead-of-None |
| library | member | joined_on | date | date-ok | date-ok |
| library | loan | book | int (fk) | fk-raw-id-input | fk-other |
| library | loan | member | int (fk) | fk-raw-id-input | fk-other |
| library | loan | borrowed_at | datetime | datetime-local-ok | text-instead-of-datetime-local |
| library | loan | due_at | datetime | datetime-local-ok | text-instead-of-datetime-local |
| library | loan | returned_at | datetime | datetime-local-ok | text-instead-of-datetime-local |
